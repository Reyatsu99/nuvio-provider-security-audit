.PHONY: research refresh reddit test

research:
	python3 scripts/run_research.py

refresh:
	python3 scripts/update_research.py

reddit:
	python3 scripts/collect_reddit.py

test:
	python3 -m unittest discover -s tests -v
