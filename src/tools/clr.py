"""확인용 치트: 지금 스테이지를 클리어시킴"""
import sys; sys.path.insert(0,'tools/py'); import mem
M=mem.Mem(); print(M.r(0x801d0468,4).hex()); M.w(0x80002ff0,(1).to_bytes(4,'big'))
