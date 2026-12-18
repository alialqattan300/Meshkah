import sys,re,unicodedata,subprocess
BIDI=dict.fromkeys(map(ord,'\u200e\u200f\u202a\u202b\u202c\u202d\u202e\ufeff'),None)
def norm(s):
    s=unicodedata.normalize('NFKC',s).translate(BIDI)
    return s
def pages(pdf):
    t=subprocess.run(['pdftotext','-enc','UTF-8',pdf,'-'],capture_output=True,text=True).stdout
    return [norm(p) for p in t.split('\f')]
if __name__=='__main__':
    ps=pages(sys.argv[1]); print(len(ps))
    for i in map(int,sys.argv[2:]): print('=====',i); print(ps[i])
