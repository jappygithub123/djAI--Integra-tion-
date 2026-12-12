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
    fm_cvbs_init(d,(uint32_t)rate,1);
    fm_cvbs_set_standard(d,standard);
    uint64_t samples=0; unsigned fields=0; size_t n; int ok=1;
    clock_t start=clock();
    while((n=fread(raw,stride,chunk,f))>0){
        for(size_t j=0;j<n;j++){
            const unsigned char *p=raw+j*stride+lane*4;
            iq[2*j]=le16(p); iq[2*j+1]=le16(p+2);
        }
        int r=fm_cvbs_process_i16(d,iq,(uint32_t)n);
        if(r<0){ok=0;break;} fields+=(unsigned)r; samples+=n;
    }
    ok=ok&&!ferror(f)&&samples==(uint64_t)bytes/stride;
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
    printf("{\"samples\":%llu,\"fields\":%u,\"hsync\":%u,\"vsync\":%u,\"color_locked\":%d,\"color_lines\":%u,\"cpu_ms\":%.3f}\n",
       (unsigned long long)samples,fields,d->hsync_count,d->vsync_count,d->color_locked,d->color_lines_count,ms);
    free(raw);free(iq);free(d);fclose(f);return ok?0:2;
}
