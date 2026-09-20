PYTHON ?= python
TASKS = setup core vulnerable secure aws azure gcp local monitoring nodered simulator test integration-test security-test attack-demo cloud-test status stop
.PHONY: $(TASKS) reset clean
$(TASKS):
	$(PYTHON) lab.py $@ $(ARGS)
reset clean:
	$(PYTHON) lab.py $@ $(ARGS)
