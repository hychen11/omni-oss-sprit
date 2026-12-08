# 冲刺文件（README.md / PLAN.md / prs.md / log/ / notes/）留在根目录原地不动，
# 站点配置、主题和构建 hook 在 web/。见 web/README.md。
VENV ?= .venv
PY   := $(VENV)/bin/python
CFG  := web/mkdocs.yml

.PHONY: install serve build clean

install:
	python3 -m venv $(VENV)
	$(PY) -m pip install -r web/requirements.txt

serve:
	$(PY) -m mkdocs serve -f $(CFG)

build:
	$(PY) -m mkdocs build --strict -f $(CFG)

clean:
	rm -rf web/site
