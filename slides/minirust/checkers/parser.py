"""Parser of mini-Rust: from the text of a program to its syntax tree.

parse(source) returns the tree that syntax.py describes, or raises ParseError.
The parser reads `let` and `let mut` alike: every variable can be assigned.
A program is the body of a block: lets and expressions separated by `;`.
A variable cannot take a name that Rust refuses for a variable, nor the name of
a function of Σ: the translation to Rust would then fail for a reason that has
nothing to do with ownership.
"""
import re
from .syntax import *
TOKEN=re.compile(r'\s+|//[^\n]*|Box::new|[A-Za-z_][A-Za-z_0-9]*|-?\d+|[{}();,=&*]')
class ParseError(ValueError): pass
# The strict and reserved keywords of Rust, edition 2024 (the Rust Reference,
# chapter Keywords: STRICT_KEYWORDS and RESERVED_KEYWORDS); `_`, self, Self,
# true and false are among the strict keywords.
KEYWORDS={'_','as','async','await','break','const','continue','crate','dyn','else','enum',
          'extern','false','fn','for','if','impl','in','let','loop','match','mod','move','mut',
          'pub','ref','return','self','Self','static','struct','super','trait','true','type',
          'unsafe','use','where','while',
          'abstract','become','box','do','final','gen','macro','override','priv','try',
          'typeof','unsized','virtual','yield'}
# The constructors of the prelude: a `let` takes them for a pattern (rustc E0530).
PRELUDE={'None','Some','Ok','Err'}
class Parser:
    def __init__(self,src,funs=()):
        self.funs=set(funs); self.ts=[]; pos=0
        for m in TOKEN.finditer(src):
            if m.start()!=pos: raise ParseError(f'Unexpected character at {pos}')
            pos=m.end(); s=m.group()
            if not s.isspace() and not s.startswith('//'): self.ts.append(s)
        if pos!=len(src): raise ParseError(f'Unexpected character at {pos}')
        self.ts.append('<end>'); self.i=0
    def peek(self): return self.ts[self.i]
    def take(self,s=None):
        x=self.peek()
        if s is not None and x!=s: raise ParseError(f'Expected {s}, got {x}')
        if x=='<end>': raise ParseError('Unexpected end of input')
        self.i+=1; return x
    def accept(self,s):
        if self.peek()==s: self.take(); return True
        return False
    # ident: an identifier that is not a keyword of Rust; the callee of a call is one.
    def ident(self):
        x=self.take()
        if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',x): raise ParseError(f'Expected identifier, got {x}')
        if x in KEYWORDS: raise ParseError(f'{x} is a keyword of Rust and cannot name a variable')
        return x
    # name: the name of a variable, where it is bound and where it is used.
    def name(self):
        x=self.ident()
        if x in PRELUDE: raise ParseError(f'{x} is a constructor of the Rust prelude and cannot name a variable')
        if x in self.funs: raise ParseError(f'{x} is the name of a function and cannot name a variable')
        return x
    def body(self,end):
        if self.peek()==end: return Unit()
        if self.accept('let'):
            self.accept('mut'); x=self.name(); self.take('='); e=self.expr(); self.take(';')
            return Let(x,e,self.body(end))
        e=self.expr()
        if self.accept(';'): return Seq(e,self.body(end))
        if self.peek()!=end: raise ParseError(f'Expected ; or {end}, got {self.peek()}')
        return e
    def expr(self):
        if self.accept('{'):
            e=self.body('}'); self.take('}'); return Block(e)
        if self.accept('('):
            if self.accept(')'): return Unit()
            e=self.expr(); self.take(')'); return e
        if self.accept('&'):
            w='mut' if self.accept('mut') else 'shr'; return Borrow(w,self.name())
        if self.accept('*'):
            x=self.name(); return SetDeref(x,self.expr()) if self.accept('=') else Deref(x)
        if self.accept('Box::new'):
            self.take('('); e=self.expr(); self.take(')'); return Box(e)
        if re.fullmatch(r'-?\d+',self.peek()):
            n=int(self.take());
            if not -(2**31)<=n<2**31: raise ParseError('Integer outside i32 range')
            return Int(n)
        if self.peek()!='<end>' and self.ts[self.i+1]=='(':
            x=self.ident(); self.take('(')
            args=[]
            if not self.accept(')'):
                args.append(self.expr())
                while self.accept(','): args.append(self.expr())
                self.take(')')
            return Call(x,*args)
        x=self.name()
        if self.accept('='): return Set(x,self.expr())
        return Var(x)

# funs: the names of the functions a program can call; by default those of Σ (tests/examples.py).
def parse(src,funs=None):
    if funs is None:
        from tests.examples import SIGS; funs=SIGS
    p=Parser(src,funs); return p.body('<end>')
