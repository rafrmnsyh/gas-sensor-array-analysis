load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 7in,3.4in
set output 'results/figures/fig_p2est.pdf'
set multiplot layout 2,1 margins 0.08,0.97,0.12,0.92 spacing 0,0.2
set xrange [0:1200]; unset xlabel
set key at graph 0.5,1.16 center top horizontal samplen 1.5 font ',7'
set ylabel 'CO di chamber (ppm)'; set yrange [-30:*]
plot D.'p2_est.dat' u 1:4 w l ls 2 t 'data saja (λ=0)', '' u 1:6 w l ls 1 t 'PINN (λ=10^{-3})', '' u 1:2 w l lc rgb '#000000' lw 2 dt 2 t 'sebenarnya'
set xlabel 'waktu sejak awal jendela uji (s)'; set ylabel 'etilena di chamber (ppm)'; set yrange [-1.5:*]
plot D.'p2_est.dat' u 1:5 w l ls 2 t 'data saja (λ=0)', '' u 1:7 w l ls 1 t 'PINN (λ=10^{-3})', '' u 1:3 w l lc rgb '#000000' lw 2 dt 2 t 'sebenarnya'
unset multiplot
