load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,2.4in
set output 'results/figures/fig_warmup.pdf'
f(x) = (x<0 ? -1 : 1)*log10(1+abs(x))
set xlabel 'waktu (s)'; set ylabel 'sign(G)·log_{10}(1+|G|)'; set xrange [0:900]
plot D.'warmup.dat' u 1:(f($2)) w l ls 1 t 'ch1', '' u 1:(f($3)) w l ls 2 t 'ch5', '' u 1:(f($4)) w l ls 3 t 'ch9', '' u 1:(f($5)) w l ls 4 t 'ch13'
