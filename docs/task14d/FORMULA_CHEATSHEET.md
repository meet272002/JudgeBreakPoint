# Formula cheatsheet

C=dot(u,v)/(||u||||v||); S=(C+1)/2; J=stored normalized overall rubric rating; D=|J−S|; d=J−S. H=(correctness+relevance+completeness+grounding)/4. E_J=|J−H|; E_S=|S−H|. MAE=mean absolute errors; RMSE=sqrt(mean squared errors). Pearson is linear association; Spearman ranks; neither is absolute agreement. Quadratic kappa=1−weighted observed disagreement/weighted chance disagreement.

R(δ)=count(D>δ)/n, with cohort/judge denominator disclosed. TP/FP/FN/TN use illustrative E_J>.25 on held-out families; precision=TP/(TP+FP), recall=TP/(TP+FN), F1=2TP/(2TP+FP+FN). Undefined denominators are null, not invented zero. Mean CI with n>1: mean±t(.975,n−1) SD/sqrt(n); error bars labelled SD are different. Family bootstrap retains all rows inside resampled source families.

Throughput=declared completed work/declared seconds. Paired speedup_i=baseline_i/optimized_i; mean ratios≠ratio of medians. Amdahl=1/((1−f)+f/s), only with compatible sequential timing scope. Paired similarities O(Bd)/output O(B), full matrix O(B²d)/output O(B²). FP16 fidelity does not measure factual accuracy. If J=.9 and C=.2 then S=.6,D=.3; without H, E_J is unknown.
