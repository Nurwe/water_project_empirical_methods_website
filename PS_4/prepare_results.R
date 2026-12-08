# Builds all data files for the Results tab (PS_4/data/paper_*.csv and extension_*.csv).
# Runs PS3_files/Rscript.R once, as it is (that file is not changed; its ggsave calls are skipped):
# first the replication part, then saves the paper's numbers; then the rest (our extension),
# then saves the extension's numbers. Run from the repo folder:  Rscript PS_4/prepare_results.R
out <- normalizePath("PS_4/data", winslash = "/")
code <- readLines("PS3_files/Rscript.R", encoding = "UTF-8")
split_at <- grep("^#save figure in folder figures", code)[1]
code_paper <- code[seq_len(split_at - 1)]
code_rest <- code[split_at:length(code)]
code_rest <- code_rest[!grepl("^ggsave", code_rest)]  # do not write the report's figure
setwd("PS3_files")
run <- function(lines) invisible(capture.output(suppressMessages(eval(parse(text = lines, encoding = "UTF-8"),
                                                                      envir = globalenv()))))

# ---------- Part 1: the paper's model (Table 3) ----------
run(code_paper)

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

# What-if calculator: each country's typical year in the paper's model
# typical = country fixed effect + average year effect + coefficients x the country's average values
whatif <- do.call(rbind, lapply(1:3, function(j) {
  m <- models_figure[[j]]
  d <- df_merged[obs(m), ]
  fe <- fixef(m)
  x <- names(scarcity)[j]
  d$fit_no_year <- fitted(m) - fe$Year[as.character(d$Year)]
  agg <- aggregate(cbind(fit_no_year, scarcity_avg = d[[x]], ln_water = lnTotal_water_withdrawal_pc,
                         ln_gdp = lnGDP) ~ CountryName, data = d, FUN = mean)
  data.frame(model = j, country = agg$CountryName,
             typical = agg$fit_no_year + mean(fe$Year[as.character(d$Year)]),
             scarcity_avg = agg$scarcity_avg, water_pc_avg = exp(agg$ln_water), gdp_pc_avg = exp(agg$ln_gdp))
}))
write.csv(whatif, file.path(out, "paper_whatif.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# ---------- Part 2: our extension ----------
run(code_rest)

# Each country-year's growth split into the pieces of the extension's regression
# (beta x change of each variable, country effect, year effect, unexplained part)
models <- list(model_greq1, model_greq2, model_greq3)
ext_scarcity <- c("lnFreshwater_withdrawal_rIR_diff", "lnFreshwaterWithdrawal_rtrwr_diff", "lnWaterStress_diff")
parts <- do.call(rbind, lapply(1:3, function(j) {
  m <- models[[j]]
  d <- df_merged_diff[obs(m), ]
  b <- coef(m)
  fe <- fixef(m)
  r <- data.frame(model = j, country = d$CountryName, iso3 = d$iso3, year = d$Year,
                  actual = 100 * d$lnGDP_diff,
                  scarcity = 100 * b[[ext_scarcity[j]]] * d[[ext_scarcity[j]]],
                  water_use = 100 * b[["lnTotal_water_withdrawal_diff"]] * d$lnTotal_water_withdrawal_diff,
                  capital = 100 * b[["lncn_diff"]] * d$lncn_diff,
                  workers = 100 * b[["lnemp_diff"]] * d$lnemp_diff,
                  drought = 100 * b[["drought"]] * d$drought,
                  country_effect = 100 * fe$iso3[as.character(d$iso3)],
                  year_effect = 100 * fe$Year[as.character(d$Year)],
                  unexplained = 100 * resid(m))
  stopifnot(max(abs(rowSums(r[, 6:13]) - r$actual)) < 1e-6)  # pieces add up to actual growth
  r
}))
parts[, 5:13] <- round(parts[, 5:13], 4)
write.csv(parts, file.path(out, "extension_growth_parts.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# Extension's coefficients and clustered standard errors
coefs <- do.call(rbind, lapply(1:3, function(j) {
  m <- models[[j]]
  data.frame(model = j, term = names(coef(m)), estimate = coef(m), se = se(m), p = pvalue(m), n = nobs(m))
}))
write.csv(coefs, file.path(out, "extension_coefs.csv"), row.names = FALSE)
