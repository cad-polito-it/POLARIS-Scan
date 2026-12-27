IMAGE_NAME = polaris_scan_env
DOCKERFILE = Dockerfile
PWD        = $(shell pwd)

.PHONY: help build run rebuild clean get_libs clean_polaris_objects

.DEFAULT_GOAL := build

## help: Shows all available commands with a brief description
help:
	@echo "Available Makefile commands:"
	@echo ""
	@sed -n 's/^##//p' $(MAKEFILE_LIST) | column -t -s ':' |  sed -e 's/^/ /'

# ==========================================
# DOCKER TARGETS
# ==========================================

## build: Builds the Docker image (default)
build:
	docker build -t $(IMAGE_NAME) -f $(DOCKERFILE) .

## run: Opens the container in interactive mode (bash) with the repository mounted
run:
	docker run -it --rm -v $(PWD):/app -w /app $(IMAGE_NAME) bash

## rebuild: Forces a rebuild of the Docker image from scratch (no cache)
rebuild:
	docker build --no-cache -t $(IMAGE_NAME) -f $(DOCKERFILE) .

## clean: Removes the Docker image
clean:
	docker rmi $(IMAGE_NAME) 2>/dev/null || true

# ==========================================
# GET LIBRARIES
# ==========================================

## get_libs: Downloads the supported cell libraries and their licences into Tech/
get_libs:
	python3 scripts/get_libs.py



# ==========================================
# CLEANUP TARGETS
# ==========================================

## clean_polaris_objects: remove all the generated files (scan netlists, reports, verilator objects)
clean_polaris_objects:
	find . -type f -name "*.scan.v" -delete
	find . -type f -name "polaris_scan.rpt" -delete
	find . -type d -name "verilator_obj" -exec rm -rf {} + 2>/dev/null || true