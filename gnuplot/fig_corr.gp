load 'gnuplot/style.gp'
set terminal pdfcairo enhanced font 'Arial,7' size 7in,3.1in
set output 'results/figures/fig_corr.pdf'
set multiplot layout 1,2 margins 0.06,0.97,0.14,0.88 spacing 0.12,0
set palette defined (0 '#2166ac', 0.5 '#f7f7f7', 1 '#b2182b'); set cbrange [-1:1]
set size ratio 1; unset grid; set xrange [0.5:16.5]; set yrange [16.5:0.5]
set xtics 1; set ytics 1; set xlabel 'kanal'; set ylabel 'kanal'
set title 'etilena–CO' font ',8'
plot D.'corr_ethylene_CO.dat' matrix u ($1+1):($2+1):3 w image notitle
set title 'etilena–metana'; unset ylabel
plot D.'corr_ethylene_methane.dat' matrix u ($1+1):($2+1):3 w image notitle
unset multiplot
