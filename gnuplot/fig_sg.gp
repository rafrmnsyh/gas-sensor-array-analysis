load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,2.3in
set output 'results/figures/fig_sg.pdf'
set xlabel 'waktu sejak 14000 s (s)'; set ylabel 'd(ln G)/dt, ch5 (s^{-1})'; set key top right
plot D.'sgdemo.dat' u 1:2 w l lc rgb '#bbbbbb' lw 1 t 'beda hingga pusat', '' u 1:3 w l ls 2 t 'SG w=5', '' u 1:4 w l ls 1 lw 1.6 t 'SG w=21'
