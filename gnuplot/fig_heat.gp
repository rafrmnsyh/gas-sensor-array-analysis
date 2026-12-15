load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,7' size 7in,2.2in
set output 'results/figures/fig_heat.pdf'
set multiplot layout 1,2 margins 0.08,0.90,0.2,0.88 spacing 0.17,0
set palette defined (0 '#ffffff', 1 '#6baed6'); unset grid
set xtics ("0" 0, "10^{-3}" 1, "10^{-2}" 2, "10^{-1}" 3, "1" 4); set ytics ("1" 0, "0.1" 1, "0.03" 2)
set xrange [-0.5:4.5]; set yrange [2.5:-0.5]
set xlabel 'λ'; set ylabel 'fraksi label'
set title 'RMSE CO (ppm)' font ',8'
plot D.'p2_heat_co.dat' matrix w image notitle, '' matrix u 1:2:(sprintf('%.1f',$3)) w labels font ',8' tc rgb '#000000' notitle
set title 'RMSE etilena (ppm)'; unset ylabel
plot D.'p2_heat_ce.dat' matrix w image notitle, '' matrix u 1:2:(sprintf('%.2f',$3)) w labels font ',8' tc rgb '#000000' notitle
unset multiplot
