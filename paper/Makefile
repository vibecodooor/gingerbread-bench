.PHONY: pdf figures clean

figures:
	python3 ../src/gingerbread_bench/export_paper_figures.py

pdf: figures
	tectonic gingerbread_bench.tex

clean:
	rm -f gingerbread_bench.aux gingerbread_bench.bbl gingerbread_bench.blg gingerbread_bench.log gingerbread_bench.out
