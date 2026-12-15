load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,2.3in
set output 'results/figures/fig_step.pdf'
set xlabel 'waktu sejak perubahan set point (s)'; set ylabel 'ln G, ch5'; set key at graph 0.98,0.45 right top
set y2label 'set point (ternormalisasi)'; set y2range [0:1.3]; set y2tics; set ytics nomirror
plot D.'stepfit.dat' u 1:4 axes x1y2 w l ls 6 t 'set point', '' u 1:2 w p pt 7 ps 0.35 lc rgb '#0072B2' t 'terukur', '' u 1:3 w l ls 2 lw 1.6 t 'model orde-1 + tunda'
