# 빌드 방법

원본 디스크, 글꼴, 외부 실행 파일, 일본어 원문이 든 자료는 저장소에 없습니다. 그래서 이 저장소만으로 바로 빌드되지는 않으며, 아래 자료를 직접 준비해야 합니다. (Windows 기준)

## 준비
- Python 3.13, NumPy, Pillow, OpenCV, numba, imageio-ffmpeg
- `work/original.iso` — 원본 ISO, `tools/wit/` — Wiimms ISO Tools, 작업 폴더에 나눔스퀘어 네오 ttf 5종과 서울한강체 EB
- `src/tools/`를 `tools/py/`로, `translation/`을 `work/tr/out`·`work/tr/img`·`work/tr/mov`·`work/tr/ev`로 복사
- `zscan.py` → `zscan2.py` → `ztmk.py`를 한 번씩 돌려 묶음 안의 그림을 뽑아 둡니다.
- `ext.py`, `mkpack.py`로 원본에서 문장을 꺼내 번호표를 만들면 `translation/out`의 번호와 이어집니다.
- 원문과 번역이 나란히 든 표(화면 스크립트, 실행 파일, 조건문, 이름 자판)는 일본어 원문이 들어 있어 뺐습니다.

## 순서
`body.py`(번역 합치기) → `txtko.py`(문장과 글꼴) → `movko.py`(동영상 자막) → `imgbuild.py`·`ci4ko.py`(그림 글자) → `brushko.py`(필살기 붓글씨) → `evsub.py`(연출 장면 자막) → `gbuild.py 결과.iso`

패치 파일: `xdelta3 -e -0 -S none -f -s 원본.iso "SD Gundam - GGeneration World (Korean).iso" SD_Gundam_GGeneration_World_Wii_KO_v1.0.xdelta`

## 검사 도구
`check.py`(글자 수·줄 수), `terms.py`·`terms2.py`(용어 통일), `emu.py`·`play.py`·`auto.py`·`win.py`(에뮬레이터 자동 조작), `jump.py`·`clr.py`(확인용 치트), `mem.py`(메모리 보기)
