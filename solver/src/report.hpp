#pragma once
#include "core.hpp"
namespace mc {
inline std::string rowstr(const Row& r){std::ostringstream o;o<<'(';for(int i=0;i<6;++i){if(i)o<<',';o<<int(r[i]);}o<<')';return o.str();}
inline std::string posstr(const Row& a,const Row& b){return rowstr(a)+" "+rowstr(b);}
inline std::string val(bool win){return win?"WIN":"LOSS";}
// Value callback returns the value from the perspective of the supplied first row.
// Keeping the formatting and perspective logic independent of the table reader lets
// tests exercise all ten opening paths without a fabricated 48-stone table.
template<class Lookup>void opening_report(Lookup value,std::ostream& out){
 Row a{4,4,4,4,4,4},b=a;
 bool root=value(a,b);out<<"root="<<val(root)<<"\n";
 int count=0;
 for(int i=0;i<6;++i){
  auto m=sow(a,b,i);bool w=value(m.same?m.a:m.b,m.same?m.b:m.a);
  if(m.same){
   out<<"prefix="<<i+1<<" value_first="<<val(w)<<" (not a completed first turn)\n";
   for(int j=0;j<6;++j)if(m.a[j]){
    auto z=sow(m.a,m.b,j);bool v=value(z.same?z.a:z.b,z.same?z.b:z.a);
    out<<"path="<<i+1<<j+1<<" value_first="<<val(z.same?v:!v)<<" same_after="<<z.same<<"\n";++count;
   }
  }else{out<<"path="<<i+1<<" value_first="<<val(!w)<<" same_after=0\n";++count;}
 }
 require(count==10,"root path count differs");
}
} // namespace mc
