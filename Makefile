# Recurring tasks, `make` lists them. The game itself needs no build step.
PORT ?= 8000
CASES ?=
# Test cases at the same time. Without a graphics card each of them keeps about two cores busy
JOBS ?= 2
VENV := .venv
PY := $(VENV)/bin/python
# A browser that is already there is used, otherwise setup downloads one (on GitHub, where CI is set, with its system libraries)
export CHROME ?= $(wildcard /opt/pw-browsers/chromium)

.DEFAULT_GOAL := help
.PHONY: help play setup check syntax names lang lint test test-world view views bench-views compare readme readme-copy cars three street people people-look sounds pipeline

help: ## List the tasks
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "  make %-12s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

play: ## Play at http://localhost:8000 (PORT=...)
	python3 -m http.server $(PORT) -d game

setup: $(VENV)/ready ## Install what the browser tests need into .venv (the test tasks do it by themselves)

$(VENV)/ready: tests/requirements.txt
	python3 -m venv $(VENV)
	$(PY) -m pip install -q --disable-pip-version-check -r tests/requirements.txt
	$(if $(CHROME),,$(PY) -m playwright install $(if $(CI),--with-deps) chromium)
	@touch $@

check: syntax names lang lint ## All quick checks: syntax, names, translation, licences

syntax: ## Syntax of game/*.js
	@for f in game/*.js; do node --check "$$f" || exit 1; done

names: ## Unknown names, wrong number of arguments
	python3 tests/names.py

lang: ## Every text of the game is in English too
	python3 tests/lang.py

lint: $(VENV)/bin/reuse ## Licence of every file is declared
	$(VENV)/bin/reuse lint -q || $(VENV)/bin/reuse lint

$(VENV)/bin/reuse: # without the browser, which it does not need
	python3 -m venv $(VENV)
	$(PY) -m pip install -q --disable-pip-version-check reuse

test: $(VENV)/ready ## Browser tests, all or CASES="start sky", JOBS=2 at the same time
	$(PY) tests/run.py -j $(JOBS) $(CASES)

test-world: ## Tests for changes to the world, roads or vehicles
	$(MAKE) test CASES="roads traffic missions"

view: ## Pictures of one place: X=-203 Z=-1, optional LX LZ (look at), EYE, TOD, SEASON
	$(if $(and $(X),$(Z)),,$(error X and Z are missing, for example: make view X=-203 Z=-1))
	$(MAKE) test CASES=view

views: ## Pictures for looking at: tests/out/walk_*.jpg, season_*.jpg
	$(MAKE) test CASES=views

people-look: ## Pictures of everybody in the game: tests/out/people_*.jpg, optional WHO="0 6"
	$(MAKE) test CASES=people

bench-views: ## Pictures of the camera flights of the benchmark: tests/out/bench_*.jpg, optional SCENE="Dorf,Wald"
	$(MAKE) test CASES=bench_views

compare: ## Same picture as on main, and how much faster? tests/out/compare.jpg. Optional SCENE="Dorf,Wald", BASE=commit, PHONE=1
	$(MAKE) test CASES=compare

readme: ## Pictures of README.md: tests/out/readme_*.jpg, look at them before readme-copy
	$(MAKE) test CASES=readme

readme-copy: ## Copy the pictures of README.md to docs/images, the title also to game/og.jpg (link preview)
	@for f in tests/out/readme_*.jpg; do cp -v "$$f" "docs/images/$${f#tests/out/readme_}" || exit 1; done
	cp -v docs/images/title.jpg game/og.jpg

three: ## Rebuild game/three-r188.js
	cd tools/three && npm ci && npm run bundle

BLENDER := tools/models/.venv
cars: $(BLENDER)/ready ## Rebuild the vehicles and the glider (game/cars.bin, game/car_*.bin) in Blender. Optional ONLY=pol,polvan: the others stay as they are
	$(BLENDER)/bin/python tools/models/blender/vehicles.py game $(if $(ONLY),--only $(ONLY))

street: $(BLENDER)/ready ## Rebuild street lamps, crossing lights, bus stop signs, traffic signs, wells, street furniture and playgrounds (game/street.bin) in Blender. BLEND=file.blend also saves the scene
	$(BLENDER)/bin/python tools/models/street.py game/street.bin $(BLEND)

people: $(BLENDER)/ready ## Rebuild the people (game/people*) in Blender from Microsoft Rocketbox, loads 1 GB the first time
	tools/models/people.sh game

$(BLENDER)/ready: # Blender as a Python package, about 430 MB. bpy 5.3 wants Python 3.13
	python3.13 -m venv $(BLENDER)
	$(BLENDER)/bin/pip install -q --disable-pip-version-check bpy==5.3.1 numpy scipy meshoptimizer pillow
	@touch $@

SOUNDS := tools/sounds/.venv
sounds: ## Rebuild the recordings (game/sounds.bin), needs ffmpeg. ONLY="burst rocket" leaves the others as they are
	test -d $(SOUNDS) || { python3 -m venv $(SOUNDS) && $(SOUNDS)/bin/pip install -q --disable-pip-version-check numpy scipy; }
	$(SOUNDS)/bin/python tools/sounds/pack.py game/sounds.bin $(ONLY)

pipeline: ## Prepare tools/pipeline/work, see docs/DATA.md
	tools/pipeline/setup.sh
