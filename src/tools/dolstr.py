"""main.dol 일본어 문자열 목록 -> work/tr/dol.json [[오프셋, 문자열]]"""
import re,json
b=open('work/orig/main.dol','rb').read(); rx=re.compile(rb'(?<=\0)(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n])+\0'); o=[]
for m in rx.finditer(b,0x38cde0):
    try: s=m[0][:-1].decode('cp932')
    except: continue
    if re.search('[ぁ-ゖァ-ヺ一-鿿]',s) and (len(s)>1): o.append([m.start(),s])
json.dump(o,open('work/tr/dol.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
