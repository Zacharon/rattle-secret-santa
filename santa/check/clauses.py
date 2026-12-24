"""Every requires/ensures/always clause of the two .rt files, as an AnTT definition over the values that it speaks of."""
import os
import re
import sys
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','')
TY={'&[u8]':'RefValue (List ℕ)','&[usize]':'RefValue (List ℕ)','&Group':'RefValue Group','usize':'ℕ','u64':'ℕ','u8':'ℕ','bool':'Bool',
 '&mut Vec<usize>':'MutValue (List ℕ)','&mut Vec<u8>':'MutValue (List ℕ)','&mut Group':'MutValue Group','Vec<u8>':'List ℕ','Vec<usize>':'List ℕ',
 '(u8, Vec<u8>)':'ℕ × List ℕ','Option<Vec<usize>>':'Option (List ℕ)','Option<usize>':'Option ℕ','(Vec<usize>, u64)':'List ℕ × ℕ','Option<Group>':'Option Group',
 "(&'a [u8], Option<&'a [u8]>)":'RefValue (List ℕ) × Option (RefValue (List ℕ))','Option<&[u8]>':'Option (RefValue (List ℕ))',"&'a [u8]":'RefValue (List ℕ)'}
def braces(s,i):
    d=0
    for j in range(i,len(s)):
        d+=(s[j]=='{')-(s[j]=='}')
        if d==0: return j
out=[]; n=0
for f in ('draw/src/lib.rt','filter/src/main.rt'):
    s=re.sub(r'//.*','',open(T+f).read())
    for m in re.finditer(r"fn (\w+)(<'a>)?\((.*?)\)(?: -> ([^\n{]+))?\n((?:    (?:requires|ensures|always))|\{)",s):
        name,_,ps,ret,_=m.groups(); i=m.start(5)
        params=[p.strip().split(': ',1) for p in re.split(r',\s*(?=\w+: )',ps) if p.strip()]
        while True:
            c=re.match(r'\s*(requires|ensures|always)( \w+)? \{',s[i:])
            if not c: break
            a=i+c.end()-1; b=braces(s,a); body=s[a+1:b]; i=b+1
            kind=c[1]; n+=1
            args=''.join(f' ({p} : {TY[t]})' for p,t in params)
            if name=='main':
                body=body.replace('this-call.inputs.arguments','arguments')
                args=' (arguments : List (List ℕ)) (io : Io)'
                if kind=='ensures': args+=' (result : ℕ)'
            elif kind=='ensures' and ret: args+=f' (result : {TY[ret.strip()]})'
            t='Type 0'
            head=f'abbrev c{n}-{name}-{kind}{(c[2] or "").replace(" ","-")} :{args} → {t}\n'
            names=' '.join(re.findall(r'[(]([\w]+) :',args))
            body=body.strip('\n'); 
            out.append(head+f'c{n}-{name}-{kind}{(c[2] or "").replace(" ","-")} {names} =\n'+'\n'.join('    '+l for l in body.split('\n'))+'\n')
print(n, 'clauses')
pre='''from Prim.Native.Nat use suc, zero
from RattleGenerated.Prelude use
    Bool, Err, List, None, Ok, Option, Result, Some, [], cond, drop, eqb, false,
    inl, inr, leb, length, ltb, max, min, not, pos, refl, take, true, ℕ, ℤ, ⊤, ◌%◌, ◌&&◌, ◌*◌, ◌++◌,
    ◌+◌, ◌-◌, ◌/◌, ◌<◌, ◌>◌, ◌^◌, ◌||◌, ◌↔◌, ◌∷◌, ◌≡◌, ◌≢◌, ◌≤◌, ◌≥◌, ◌⊎◌
from RattleOwnership.References use MutValue, RefValue
use Rattle.draw.specs as specs
from Rattle.draw.specs use Group
use Rattle.draw.specs.Choose as twin
use Rattle.draw.specs.Words as words
from Rattle.draw.specs use Ends, MayWrite, read
from Rattle.cli.specs.Filter use Exits, OnCourse
from Rattle.std.specs.System.Io use Own, all_calls
from RattleDescriptions.Io.Sessions use Log

record Io : Type 0 where
  log : Log

'''
open(sys.argv[1],'w').write(pre+'\n'.join(out))
