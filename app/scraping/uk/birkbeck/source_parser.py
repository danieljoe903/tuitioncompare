"""Capture official sources for a read-only exact-intake fee assessment."""
import json,re,hashlib,concurrent.futures
from html.parser import HTMLParser
from urllib.request import urlopen,Request
from pathlib import Path
from datetime import datetime,timezone

class Parse(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[];self.a=None;self.links=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  if t in ('h1','h2','h3','h4','h5','p','li','div','dt','dd','br'):self.parts.append('\n')
  if t=='a':self.a=[dict(a).get('href',''),'']
 def handle_data(self,d):
  if not self.skip:
   self.parts.append(d)
   if self.a:self.a[1]+=d
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
  if t in ('h1','h2','h3','h4','h5','p','li','div','dt','dd'):self.parts.append('\n')
  if t=='a' and self.a:self.links.append({'url':self.a[0],'label':' '.join(self.a[1].split())});self.a=None
 def text(self):return '\n'.join(' '.join(x.split()) for x in ''.join(self.parts).splitlines() if x.strip())
def parse(s):p=Parse();p.feed(s);return p
def section(s,id):
 m=re.search(r'<h2\b[^>]*\bid=["\']'+re.escape(id)+r'["\'][^>]*>',s,re.I)
 if not m:return ''
 end=re.search(r'<h2\b',s[m.end():],re.I)
 return s[m.start():m.end()+end.start()] if end else s[m.start():]

