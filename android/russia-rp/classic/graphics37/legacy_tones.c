/* Decode the RRG2 colour stage with the exact DXT palette-mode rules of GraphicsPack. */
#include <stddef.h>
#include <stdint.h>
int recolor(uint8_t *bytes, size_t length, unsigned stride, unsigned marker, const uint8_t *table) {
    for (size_t pos=0; pos<length; ) {
        if (marker && bytes[pos]==marker) pos+=2;
        if (pos>length || stride>length-pos || (stride!=8 && stride!=16)) return 0;
        uint8_t *p=bytes+pos+stride-8;
        unsigned a=p[0]|p[1]<<8, b=p[2]|p[3]<<8;
        unsigned x=table[2*a]|table[2*a+1]<<8, y=table[2*b]|table[2*b+1]<<8;
        if (stride!=8 || (((a>b)==(x>y)) && (!marker || (x&255)!=marker))) {
            p[0]=x; p[1]=x>>8; p[2]=y; p[3]=y>>8;
        }
        pos+=stride;
    }
    return 1;
}
