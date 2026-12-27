"""돌핀 상태 저장/불러오기: ss.py save|load"""
import sys; sys.path.insert(0,'tools/py'); import emu
k='up' if sys.argv[1]=='save' else 'down'
emu.cmd(['down l2','wait 0.1',f'press {k} 0.2','wait 0.1','up l2','wait 1.5'])
