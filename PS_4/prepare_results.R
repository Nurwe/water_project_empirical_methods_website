# Builds the data files for the Results tab (PS_4/data/paper_*.csv).
# Runs the replication part of PS3_files/Rscript.R as it is (that file is not changed),
# then saves the models' numbers. Run from the repo folder:  Rscript PS_4/prepare_results.R
out <- normalizePath("PS_4/data", winslash = "/")
code <- readLines("PS3_files/Rscript.R", encoding = "UTF-8")
code <- code[seq_len(grep("^#save figure in folder figures", code)[1] - 1)]
setwd("PS3_files")
eval(parse(text = code, encoding = "UTF-8"))

# Table 3: coefficients and clustered standard errors
tab3 <- do.call(rbind, lapply(1:3, function(j) {
  m <- models_figure[[j]]
  data.frame(model = j, term = names(coef(m)), estimate = coef(m), se = se(m), p = pvalue(m),
             n = nobs(m), r2 = fitstat(m, "r2")$r2, within_r2 = fitstat(m, "wr2")$wr2,
             countries = m$fixef_sizes[["iso3"]])
}))
write.csv(tab3, file.path(out, "paper_table3.csv"), row.names = FALSE)

# Fitted against actual growth, one row per observation
fit <- do.call(rbind, lapply(1:3, function(j) {
  m <- models_figure[[j]]
  d <- df_merged[obs(m), ]
  data.frame(model = j, country = d$CountryName, year = d$Year,
             actual = round(d$GDP_gr, 3), fitted = round(fitted(m), 3))
}))
write.csv(fit, file.path(out, "paper_fit.csv"), row.names = FALSE, fileEncoding = "UTF-8")
