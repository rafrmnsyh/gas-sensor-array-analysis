load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,3.4in
set output 'results/figures/fig_firresp.pdf'
set multiplot layout 2,1 margins 0.16,0.97,0.11,0.96 spacing 0,0.15
set ylabel 'magnitudo (dB)'; set yrange [-110:5]
set xlabel 'frekuensi (Hz), tahap 1: 100→10 Hz'; set xrange [0:50]
set arrow 1 from 5,graph 0 to 5,graph 1 nohead dt 2; set arrow 2 from 6,graph 0 to 6,graph 1 nohead dt 3
plot D.'firresp1.dat' u 1:2 w l ls 1 t 'FIR Kaiser 253 tap'
unset arrow
set xlabel 'frekuensi (Hz), tahap 2: 10→1 Hz'; set xrange [0:5]
set arrow 1 from 0.5,graph 0 to 0.5,graph 1 nohead dt 2; set arrow 2 from 0.6,graph 0 to 0.6,graph 1 nohead dt 3
plot D.'firresp2.dat' u 1:2 w l ls 2 t 'FIR Kaiser 253 tap'
unset multiplot
