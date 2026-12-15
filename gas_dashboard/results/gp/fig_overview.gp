set terminal pdfcairo size 17cm,17cm font 'Helvetica,8' enhanced
set output 'results\figures/fig_overview.pdf'
set encoding utf8
set grid lw 0.4 lc rgb '#cccccc'; set key off
set multiplot layout 3,3 margins 0.07,0.98,0.07,0.95 spacing 0.14,0.11
set title 'UCI 322: sinyal terproses (sampel 96)'; set xlabel 'detik dalam jendela'; set ylabel 'respons (satuan sensor)'
set yrange [*:*]; set ylabel 'respons (satuan sensor)'; plot for [c=2:16] 'results\gp/uci322_sig.dat' u 1:c w l lw 0.8 notitle
set title 'UCI 322: PCA (PC1 51%, PC2 23%)'; set xlabel 'PC1'; set ylabel 'PC2'; set palette defined (0 '#0072B2', 1 '#D55E00'); set cbrange [*:*]; set cblabel 'target' offset 0,0
set xrange [-17.05:14.32]; set yrange [-8.878:17.96]
plot 'results\gp/uci322_pca.dat' u 1:2:3 w p pt 7 ps 0.35 lc palette notitle; set autoscale xy
set title 'UCI 322: CO (ppm) (CV grup, RF)'; set xlabel 'aktual'; set ylabel 'prediksi'; unset colorbox
plot 'results\gp/uci322_pred.dat' u 1:2 w p pt 7 ps 0.3 lc rgb '#009E73' notitle, x w l lc rgb '#555555' dt 2 notitle; set colorbox
set title 'UCI 308: sinyal terproses (sampel 22)'; set xlabel 'indeks waktu (blok 30 titik)'; set ylabel 'respons (satuan sensor)'
set yrange [*:*]; set ylabel 'respons (satuan sensor)'; plot for [c=2:17] 'results\gp/uci308_sig.dat' u 1:c w l lw 0.8 notitle
set title 'UCI 308: PCA (PC1 80%, PC2 9%)'; set xlabel 'PC1'; set ylabel 'PC2'; set palette defined (0 '#0072B2', 1 '#D55E00'); set cbrange [*:*]; set cblabel 'target' offset 0,0
set xrange [-17.99:24.81]; set yrange [-13.55:4.146]
plot 'results\gp/uci308_pca.dat' u 1:2:3 w p pt 7 ps 0.35 lc palette notitle; set autoscale xy
set title 'UCI 308: etanol (ppm) (CV grup, RF)'; set xlabel 'aktual'; set ylabel 'prediksi'; unset colorbox
plot 'results\gp/uci308_pred.dat' u 1:2 w p pt 7 ps 0.3 lc rgb '#009E73' notitle, x w l lc rgb '#555555' dt 2 notitle; set colorbox
set title 'UCI 270: sinyal terproses (sampel 10422)'; set xlabel 'indeks deskriptor (1-8)'; set ylabel 'respons (satuan sensor)'
set yrange [*:*]; set ylabel 'asinh(respons)'; plot for [c=2:17] 'results\gp/uci270_sig.dat' u 1:(asinh(column(c))) w lp pt 7 ps 0.3 lw 0.8 notitle
set title 'UCI 270: PCA (PC1 61%, PC2 12%)'; set xlabel 'PC1'; set ylabel 'PC2'; set palette defined (0 '#0072B2', 1 '#D55E00'); set cbrange [*:*]; set cblabel 'target' offset 0,0
set xrange [-15.97:34.85]; set yrange [-9.418:6.812]
plot 'results\gp/uci270_pca.dat' u 1:2:3 w p pt 7 ps 0.35 lc palette notitle; set autoscale xy
set title 'UCI 270: konsentrasi (ppmv) (CV grup, RF)'; set xlabel 'aktual'; set ylabel 'prediksi'; unset colorbox
plot 'results\gp/uci270_pred.dat' u 1:2 w p pt 7 ps 0.3 lc rgb '#009E73' notitle, x w l lc rgb '#555555' dt 2 notitle; set colorbox
unset multiplot
