load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,4.2in
set output 'results/figures/fig_p1sim.pdf'
set multiplot layout 3,1 margins 0.15,0.97,0.09,0.93 spacing 0,0.12
set xrange [0:1000]; set ylabel 'ln G'; set key at graph 0.5,1.2 center top horizontal samplen 1.5 font ',7'
unset xlabel
plot D.'p1_sim.dat' u 1:2 w l lc rgb '#888888' lw 1.2 t 'ch4 terukur', '' u 1:3 w l ls 2 t 'simulasi'
plot D.'p1_sim.dat' u 1:4 w l lc rgb '#888888' lw 1.2 t 'ch5 terukur', '' u 1:5 w l ls 2 t 'simulasi'
set xlabel 'waktu sejak re-inisialisasi (s)'
plot D.'p1_sim.dat' u 1:6 w l lc rgb '#888888' lw 1.2 t 'ch9 terukur', '' u 1:7 w l ls 2 t 'simulasi'
unset multiplot
