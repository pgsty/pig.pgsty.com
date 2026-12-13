HUGO ?= hugo
BIND ?= 127.0.0.1
PORT ?=
THEME_DIR ?= ../oink

.DEFAULT_GOAL := dev

.PHONY: b build c check d debug dev s serve

b: build
c: check
d: debug
s: serve

dev:
	@GOWORK=off HUGO_MODULE_WORKSPACE=off HUGO_MODULE_REPLACEMENTS='github.com/pgsty/oink -> $(abspath $(THEME_DIR))' \
		$(HUGO) server --renderToMemory --bind "$(BIND)" $(if $(strip $(PORT)),--port "$(PORT)")

debug: dev

serve:
	@GOWORK=off $(HUGO) server --environment production --minify \
		--disableFastRender --disableLiveReload \
		--bind "$(BIND)" $(if $(strip $(PORT)),--port "$(PORT)")

build:
	@GOWORK=off $(HUGO) build --minify --cleanDestinationDir

check:
	@GOWORK=off go mod download github.com/pgsty/oink
	@GOWORK=off go mod verify
	@GOWORK=off $(HUGO) build --minify --cleanDestinationDir --printPathWarnings --printI18nWarnings
	python3 bin/check_markdown.py content public --archive archive/common $(addprefix --archive ,$(wildcard archive/v[0-9]*.[0-9]*))
	python3 bin/check_design.py
	python3 bin/check_internal_links.py public
	python3 "$$(GOWORK=off go list -m -f '{{.Dir}}' github.com/pgsty/oink)/bin/check-version-links.py" --public public --base-url https://pig.pgsty.com/
