load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,8' size 3.45in,3.4in
set output 'results/figures/fig_scatter.pdf'
set fit quiet; set fit logfile 'results/analysis/gp/fit.log'
f(x)=a+b*log(x); g(x)=c+d*log(x)
fit f(x) D.'scatter_co.dat' u 1:2 via a,b
fit g(x) D.'scatter_ce.dat' u 1:2 via c,d
set multiplot layout 2,1 margins 0.15,0.97,0.10,0.97 spacing 0,0.16
set xlabel 'konsentrasi CO (ppm), etilena = 0'; set ylabel 'ln G (plateau), ch5'
plot D.'scatter_co.dat' u 1:2 w p pt 7 ps 0.4 lc rgb '#0072B2' t 'plateau', f(x) w l ls 2 t sprintf('a+b ln c, b=%.2f', b)
set xlabel 'konsentrasi etilena (ppm), CO = 0'
plot D.'scatter_ce.dat' u 1:2 w p pt 7 ps 0.4 lc rgb '#009E73' t 'plateau', g(x) w l ls 2 t sprintf('a+b ln c, b=%.2f', d)
unset multiplot
