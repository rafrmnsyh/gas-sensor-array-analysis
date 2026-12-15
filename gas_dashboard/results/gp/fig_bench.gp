set terminal pdfcairo size 14cm,6.5cm font 'Helvetica,8'
set output 'results\figures/fig_bench.pdf'
set style data histogram; set style histogram cluster gap 1; set style fill solid 0.85 border -1; set boxwidth 0.9
set grid y lw 0.4 lc rgb '#cccccc'; set key top left font ',7' ; set xtics rotate by -35 font ',8'
set ylabel 'skill regresi | akurasi kelas'; set yrange [-1.05:1.05]
set arrow from graph 0,first 0 to graph 1,first 0 nohead lc rgb '#555555'
plot 'results\gp/bench.dat' u 2:xtic(1) t 'RF' lc rgb '#0072B2', '' u 3 t 'kNN' lc rgb '#D55E00', '' u 4 t 'SVM' lc rgb '#009E73', '' u 5 t 'Linear' lc rgb '#E69F00'
