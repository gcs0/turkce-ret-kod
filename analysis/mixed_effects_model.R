# Soru: Baglam, insanlarin "rituel" deme olasiligini degistiriyor mu?
# Calistirma (ana klasorde): Rscript analysis/mixed_effects_model.R      Birkac dakika surebilir.
library(mgcv)
d <- read.csv("results/human/mixed_model_data.csv", stringsAsFactors = TRUE)   # her satir = bir kisinin bir cevabi

# 1) Ham yuzdeler: modelsiz, sadece sayma
cat("\nHam yuzde 'rituel' diyen:\n"); print(round(100 * tapply(d$rituel_dedi, d$baglam, mean), 1))

# 2) Kisi kisi: kac kisi rituel baglamda daha sik "rituel" dedi?
k <- tapply(d$rituel_dedi, list(d$kisi, d$baglam), mean)
cat("\nBeklenen yonde olan kisi:", sum(k[, "rituel"] > k[, "gercek"]), "/", nrow(k), "\n")

# 3) Karma lojistik model
d$b <- ifelse(d$baglam == "rituel", 0.5, -0.5)
contrasts(d$kategori) <- contr.sum(6)
m <- gam(rituel_dedi ~ b + kategori +
           s(kisi, bs = "re") + s(kisi, b, bs = "re") +   # her kisinin kendi egilimi ve baglama duyarliligi
           s(cift, bs = "re") + s(cift, b, bs = "re"),    # her ciftin kendi egilimi ve baglama duyarliligi
         data = d, family = binomial, method = "ML")
cat("\nBaglamin etkisi (b satiri):\n"); print(round(summary(m, re.test = FALSE)$p.table["b", ], 4))
