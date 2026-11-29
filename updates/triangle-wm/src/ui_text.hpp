#pragma once
#include "ui_font_generated.hpp"
#include <string>
namespace ui_text {
// Strict, bounded UTF-8 decoder. Malformed input consumes one byte as '?'.
inline uint32_t next(const std::string&s,size_t&i){
 unsigned c=uint8_t(s[i++]);if(c<128)return c;
 unsigned n=c>=0xc2&&c<=0xdf?1:c>=0xe0&&c<=0xef?2:c>=0xf0&&c<=0xf4?3:0;
 if(!n||i+n>s.size())return '?';uint32_t cp=c&((1u<<(6-n))-1);
 for(unsigned k=0;k<n;k++){unsigned b=uint8_t(s[i+k]);if((b&0xc0)!=0x80)return '?';cp=(cp<<6)|(b&63);}
 if((n==1&&cp<128)||(n==2&&cp<0x800)||(n==3&&cp<0x10000)||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return '?';
 i+=n;return cp;
}
inline bool valid(const std::string&s){for(size_t i=0;i<s.size();){size_t start=i;auto cp=next(s,i);if(cp=='?'&&s[start]!='?')return false;if(cp<32&&cp!='\n'&&cp!='\t')return false;}return true;}
inline int width(const std::string&s,unsigned scale=1){int w=0;for(size_t i=0;i<s.size();)w+=boayo_font::advance(next(s,i))*int(scale);return w;}
}
