load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,2.5in
set output 'results/figures/fig_psd.pdf'
set logscale xy; set xrange [0.006:50]; set yrange [1e-2:1e10]
set format y '10^{%L}'; set key left bottom font ',7'
set xlabel 'frekuensi (Hz)'; set ylabel 'PSD (konduktansi^2/Hz)'
set arrow 1 from 0.05,graph 0 to 0.05,graph 1 nohead dt 2 lc rgb '#555555'
set arrow 2 from 39.97,graph 0 to 39.97,graph 1 nohead dt 3 lc rgb '#555555'
set arrow 3 from 0.5,graph 0 to 0.5,graph 1 nohead dt 4 lc rgb '#999999'
set label 1 '0.05 Hz' at 0.056,2e9 font ',6'
set label 2 '≈40 Hz' at 24,3e3 font ',6'
set label 3 'Nyquist 0.5 Hz (desimasi 1 Hz)' at 0.56,2e1 font ',6' rotate by 90
plot D.'psd.dat' u 1:2 w l ls 1 t 'ch4', '' u 1:3 w l ls 2 t 'ch5', '' u 1:4 w l ls 3 t 'ch9'
