#!/bin/bash
# 전체 재빌드 (에뮬레이터를 끈 뒤 실행)
cd "$(dirname "$0")/.."; export PYTHONUTF8=1; set -e
python tools/py/body.py; python tools/py/txtko.py; python tools/py/imgbuild.py; python tools/py/ci4ko.py; python tools/py/brushko.py; python tools/py/evsub.py; python tools/py/gbuild.py "SD Gundam - GGeneration World (Korean).iso"
