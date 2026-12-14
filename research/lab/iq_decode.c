/* SPDX-License-Identifier: MIT — host-only offline IQ adapter */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <errno.h>
#include <time.h>
#include <string.h>
#include "fm_cvbs_demod.h"

static int parse(const char *s,unsigned long *n) {
    char *end; errno=0;
    if (*s<'0'||*s>'9') return 0;
    *n=strtoul(s,&end,10); return !errno&&!*end;
}
static int16_t le16(const unsigned char *p) {
    unsigned v=(unsigned)p[0]|((unsigned)p[1]<<8);
    return (int16_t)(v>=32768?(int)v-65536:(int)v);
}
/* A sampled mute still consumes time. Isolated zero-valued ADC samples are
 * normal. Only a run of >=16 complex zeros qualifies as an exact mute.
 * Keep phase for a short mute, but discard stale lock after half a field. */
static void mute(fm_cvbs_demod_t *d, uint32_t count) {
    unsigned lines = d->force_std == CVBS_STD_PAL ? 313 : 263;
    d->sample_idx += count;
    d->line_len = 0;
    d->sync_run = d->in_sync = 0;
    d->sync_int = 0;
    d->line_pos += count;
    while (d->line_pos >= d->nom_line_samples) {
        d->line_pos -= d->nom_line_samples;
        d->cur_line = (d->cur_line + 1) % lines;
        if (d->vsync_cooldown > 0) d->vsync_cooldown--;
    }
    if (count >= d->nom_line_samples * lines / 2) {
        uint32_t rate = d->sample_rate_hz;
        cvbs_std_t standard = d->force_std;
        uint32_t h = d->hsync_count, v = d->vsync_count, c = d->color_lines_count;
        fm_cvbs_init(d,rate,1);
        fm_cvbs_set_standard(d,standard);
        d->hsync_count = h;
        d->vsync_count = v;
        d->color_lines_count = c;
    }
}

static int flush_zeros(fm_cvbs_demod_t *d, uint32_t zeros, uint32_t *muted) {
    static const int16_t silent[32] = {0};
    if (!zeros) return 0;
    if (zeros < 16) return fm_cvbs_process_i16(d,silent,zeros);
    mute(d,zeros);
    *muted += zeros;
    return 0;
}

/* Carry zero runs across block boundaries. Never join separate captures. */
static int feed(fm_cvbs_demod_t *d, const int16_t *iq, size_t n,
                uint32_t *zeros, uint32_t *muted) {
    int fields = 0;
    for (size_t j=0; j<n;) {
        if (!iq[j*2] && !iq[j*2+1]) {
            (*zeros)++;
            j++;
            continue;
        }
        int r = flush_zeros(d,*zeros,muted);
        if (r < 0) return -1;
        fields += r;
        *zeros = 0;
        size_t first = j;
        while (j<n && (iq[2*j] || iq[2*j+1])) j++;
        r = fm_cvbs_process_i16(d,iq+2*first,(uint32_t)(j-first));
        if (r < 0) return -1;
        fields += r;
    }
    return fields;
}

/* Count rows with actual within-line contrast, excluding blank padding. */
static unsigned contrast_rows(const fm_cvbs_demod_t *d) {
    unsigned rows = 0;
    for (int y=0; y<d->out_h; y++) {
        unsigned low=255, high=0;
        for (int x=20; x<620; x++) {
            uint32_t v=d->fb[y*640+x];
            unsigned luma=(77*((v>>16)&255)+150*((v>>8)&255)+29*(v&255))>>8;
            if (luma < low) low=luma;
            if (luma > high) high=luma;
        }
        if (high-low>=24) rows++;
    }
    return rows;
}

int main(int argc,char **argv) {
    unsigned long rate,lanes,lane,chunk;
    if((argc!=6&&argc!=8)||!parse(argv[2],&rate)||!parse(argv[3],&lanes)||
       !parse(argv[4],&lane)||!parse(argv[5],&chunk)||
       (rate!=7680000&&rate!=15360000&&rate!=30720000)||
       (lanes!=1&&lanes!=2)||lane>=lanes||!chunk||chunk>65536) {
        fprintf(stderr,"usage: iq_decode FILE RATE_HZ LANES LANE CHUNK_SAMPLES [NTSC|PAL OUTPUT.ppm]\n"); return 2;
    }
    cvbs_std_t standard=CVBS_STD_NTSC;
    if(argc==8){
        if(!strcmp(argv[6],"PAL")) standard=CVBS_STD_PAL;
        else if(strcmp(argv[6],"NTSC")) return 2;
    }
    FILE *f=fopen(argv[1],"rb"); if(!f) return 2;
    size_t stride=4*lanes;
    if(fseek(f,0,SEEK_END)){fclose(f);return 2;}
    long bytes=ftell(f);
    if(bytes<=0||(unsigned long)bytes%stride||bytes>64*1024*1024||fseek(f,0,SEEK_SET)){fclose(f);return 2;}
    unsigned char *raw=malloc(chunk*stride);
    int16_t *iq=malloc(chunk*2*sizeof(*iq));
    fm_cvbs_demod_t *d=calloc(1,sizeof(*d));
    if(!raw||!iq||!d){free(raw);free(iq);free(d);fclose(f);return 2;}
    fm_cvbs_demod_t *best=malloc(sizeof(*best));
    if(!best){free(raw);free(iq);free(d);fclose(f);return 2;}
    uint64_t samples=(uint64_t)bytes/stride;
    unsigned fields=0, selected=0, rows=0;
    uint32_t muted=0;
    int ok=1;
    /* Short snapshots can start anywhere in the line. Try eight equally
     * spaced initial line phases without dropping, padding or repeating
     * samples within any pass. Prefer supported colour lines, then sync. */
    unsigned attempts = samples < rate/(standard==CVBS_STD_PAL ? 50 : 60) ? 8 : 1;
    clock_t start=clock();
    for(unsigned phase=0; phase<attempts && ok; phase++){
        if(fseek(f,0,SEEK_SET)){ok=0;break;}
        fm_cvbs_init(d,(uint32_t)rate,1);
        fm_cvbs_set_standard(d,standard);
        d->line_pos=d->nom_line_samples*phase/8.0f;
        uint64_t seen=0;
        uint32_t zeros=0, silent=0;
        unsigned returned=0;
        size_t n;
        while((n=fread(raw,stride,chunk,f))>0){
            for(size_t j=0;j<n;j++){
                const unsigned char *p=raw+j*stride+lane*4;
                iq[2*j]=le16(p); iq[2*j+1]=le16(p+2);
            }
            int r=feed(d,iq,n,&zeros,&silent);
            if(r<0){ok=0;break;}
            returned+=(unsigned)r;
            seen+=n;
        }
        int r=flush_zeros(d,zeros,&silent);
        if(!ok || r<0 || ferror(f) || seen!=samples){ok=0;break;}
        returned+=(unsigned)r;
        if(!phase || d->color_lines_count>best->color_lines_count ||
            (d->color_lines_count==best->color_lines_count && d->hsync_count>best->hsync_count)){
            *best=*d;
            selected=phase;
            fields=returned;
            muted=silent;
        }
    }
    free(d);
    if(!ok){free(raw);free(iq);free(best);fclose(f);return 2;}
    d=best;
    rows=contrast_rows(d);
    double ms=1000.0*(clock()-start)/CLOCKS_PER_SEC;
    if(ok&&argc==8){
        int h=standard==CVBS_STD_PAL?288:240;
        FILE *o=fopen(argv[7],"wb");
        if(!o) ok=0;
        else {
            if(fprintf(o,"P6\n640 %d\n255\n",h)<0) ok=0;
            for(int y=0;y<h&&ok;y++) for(int x=0;x<640;x++){
                uint32_t v=d->fb[y*640+x];
                unsigned char px[3]={(unsigned char)(v>>16),(unsigned char)(v>>8),(unsigned char)v};
                if(fwrite(px,1,3,o)!=3){ok=0;break;}
            }
            if(fclose(o)) ok=0;
        }
    }
    printf("{\"samples\":%llu,\"fields\":%u,\"hsync\":%u,\"vsync\":%u,"
           "\"color_locked\":%d,\"color_lines\":%u,\"contrast_rows\":%u,"
           "\"muted_samples\":%u,\"phase_eighths\":%u,\"passes\":%u,\"cpu_ms\":%.3f}\n",
           (unsigned long long)samples,fields,d->hsync_count,d->vsync_count,
           d->color_locked,d->color_lines_count,rows,muted,selected,attempts,ms);
    free(raw);free(iq);free(d);fclose(f);return ok?0:2;
}
