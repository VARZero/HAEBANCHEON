#pragma once
// A rectangular ready window uses the projector's existing preserve-outside
// mode. No CPU cell mask, readback, alpha channel or hardware change is needed.
struct RectLayer {
 int window=0;uint64_t version=0;
 bool operator==(const RectLayer&o)const{return window==o.window&&version==o.version;}
};
struct RectTile {
 int seed=-1;std::vector<RectLayer> layers;uint64_t version=0;
 bool same(const RectTile&o)const{return seed==o.seed&&layers==o.layers;}
};
static bool rect_whole(const boayo::Descriptor&d){
 // Conservative affine extrema over a box containing both sample lattices.
 // A false result only adds one seed copy; a true result must cover every cell.
 for(unsigned bits=0;bits<8;bits++){
  std::array<int64_t,3> q{};
  for(unsigned k=0;k<3;k++)q[k]=int32_t(d[6+4*k])+int64_t(bits&1?31:0)*int32_t(d[7+4*k])+
    int64_t(bits&2?31:0)*int32_t(d[8+4*k])+int64_t(bits&4?1:0)*int32_t(d[9+4*k]);
  if(!boayo::covered(d,q))return false;
 }
 return true;
}
