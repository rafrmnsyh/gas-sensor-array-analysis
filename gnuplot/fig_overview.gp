load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 7in,5.6in
set output 'results/figures/fig_overview.pdf'
set multiplot layout 3,1 margins 0.08,0.93,0.07,0.93 spacing 0,0.17
set key at graph 0.5,1.14 center top horizontal maxcols 5 samplen 1.5 font ',7'
set xlabel 'waktu (jam)' offset 0,0.6; set ylabel 'set point (ppm)'
set xrange [0:11.7]; set yrange [0:620]
plot D.'overview.dat' u 1:2 w l ls 1 t 'CO (ppm)', '' u 1:3 w l ls 2 t 'etilena ×25 (ppm)'

set ylabel 'konduktansi (×10^3)'; set yrange [0:12]
plot D.'overview.dat' u 1:4 w l ls 1 t 'ch1', '' u 1:5 w l ls 2 t 'ch4', '' u 1:6 w l ls 3 t 'ch5', '' u 1:7 w l ls 4 t 'ch9', '' u 1:8 w l lc rgb '#888888' dt 3 lw 1 t 'ch2 (rusak)'
set xlabel 'waktu sejak 14000 s (s)'; set xrange [0:1200]; set ylabel 'set point (ppm)'; set yrange [0:620]
set y2label 'respons ternormalisasi'; set y2range [0.3:1.05]; set y2tics; set ytics nomirror
plot D.'zoom.dat' u 1:2 w l ls 1 t 'CO', '' u 1:3 w l ls 2 t 'etilena ×25', '' u 1:4 axes x1y2 w l ls 3 t 'ch1 (skala, sb. kanan)', '' u 1:5 axes x1y2 w l ls 4 t 'ch5 (skala, sb. kanan)'
unset multiplot
