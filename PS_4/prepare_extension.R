# Builds PS_4/data/extension_growth_parts.csv for the Results tab: each country-year's growth split
# into the pieces of the extension's regression (beta x change of each variable, country effect,
# year effect, unexplained part). Runs PS3_files/Rscript.R as it is (that file is not changed).
# Run from the repo folder:  Rscript PS_4/prepare_extension.R
out <- normalizePath("PS_4/data", winslash = "/")
code <- readLines("PS3_files/Rscript.R", encoding = "UTF-8")
code <- code[!grepl("^ggsave", code)]  # do not write the report's figure
setwd("PS3_files")
invisible(capture.output(suppressMessages(eval(parse(text = code, encoding = "UTF-8")))))

models <- list(model_greq1, model_greq2, model_greq3)
scarcity <- c("lnFreshwater_withdrawal_rIR_diff", "lnFreshwaterWithdrawal_rtrwr_diff", "lnWaterStress_diff")
parts <- do.call(rbind, lapply(1:3, function(j) {
  m <- models[[j]]
  d <- df_merged_diff[obs(m), ]
  b <- coef(m)
  fe <- fixef(m)
  r <- data.frame(model = j, country = d$CountryName, iso3 = d$iso3, year = d$Year,
                  actual = 100 * d$lnGDP_diff,
                  scarcity = 100 * b[[scarcity[j]]] * d[[scarcity[j]]],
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

coefs <- do.call(rbind, lapply(1:3, function(j) {
  m <- models[[j]]
  data.frame(model = j, term = names(coef(m)), estimate = coef(m), se = se(m), p = pvalue(m), n = nobs(m))
}))
write.csv(coefs, file.path(out, "extension_coefs.csv"), row.names = FALSE)
