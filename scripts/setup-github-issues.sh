#!/usr/bin/env bash
# scripts/setup-github-issues.sh
# Push yapıldıktan sonra GitHub'da milestone ve issue oluşturur.
# Gereksinim: gh CLI (GitHub CLI) authenticated.
#
# Kullanım: ./scripts/setup-github-issues.sh
# Idempotent: mevcut milestone varsa atlıyor.

set -euo pipefail

REPO="EmirhanCalik/pi5-llm-runtime"

echo "=== GitHub milestone ve issue oluşturma ==="
echo "Repo: $REPO"
echo ""

# --- Milestones ---
declare -A MILESTONES=(
  ["Faz 0: Repo hazırlığı"]="Repo yapısı, lisans, CI, issue'lar. Pi gerekmez."
  ["Faz 1: Runtime ve benchmark"]="llama.cpp build, benchmark matrisi, ilk ölçüm. Pi gerekir."
  ["Faz 2: Ayar ve servis"]="Sistem ayarları, systemd servisi, router, kurulum. Pi gerekir."
  ["Faz 3: Kendi çekirdek"]="NEON/dotprod matvec, BitNet, mikro-benchmark."
)

for title in "Faz 0: Repo hazırlığı" "Faz 1: Runtime ve benchmark" "Faz 2: Ayar ve servis" "Faz 3: Kendi çekirdek"; do
  desc="${MILESTONES[$title]}"
  existing=$(gh api "repos/$REPO/milestones" --jq ".[] | select(.title == \"$title\") | .number" 2>/dev/null || true)
  if [ -n "$existing" ]; then
    echo "Milestone zaten var: '$title' (#$existing)"
  else
    gh api "repos/$REPO/milestones" -f title="$title" -f description="$desc" -f state="open" > /dev/null
    echo "Milestone oluşturuldu: '$title'"
  fi
done

echo ""

# --- Labels ---
LABELS=("needs-pi" "no-pi" "bench" "serve" "tune" "engine" "docs")
LABEL_COLORS=("d73a4a" "0e8a16" "1d76db" "5319e7" "fbca04" "b60205" "0075ca")

for i in "${!LABELS[@]}"; do
  label="${LABELS[$i]}"
  color="${LABEL_COLORS[$i]}"
  if gh label create "$label" --repo "$REPO" --color "$color" --force 2>/dev/null; then
    echo "Label oluşturuldu/güncellendi: $label"
  else
    echo "Label oluşturulamadı (muhtemelen zaten var): $label"
  fi
done

echo ""

# --- Issues ---
# Faz 0
create_issue() {
  local title="$1"
  local body="$2"
  local milestone="$3"
  local labels="$4"

  existing=$(gh issue list --repo "$REPO" --search "\"$title\" in:title" --json number --jq '.[0].number' 2>/dev/null || true)
  if [ -n "$existing" ] && [ "$existing" != "null" ]; then
    echo "Issue zaten var: '$title' (#$existing)"
    return
  fi

  gh issue create --repo "$REPO" \
    --title "$title" \
    --body "$body" \
    --milestone "$milestone" \
    --label "$labels" > /dev/null
  echo "Issue oluşturuldu: '$title'"
}

# Faz 0
create_issue "[0.1] Ayrı git repo" "Bu klasörü bağımsız git reposuna çevir. Remote yalnızca GitHub.\n\nBitiş: git remote -v yalnızca GitHub'ı gösterir." "Faz 0: Repo hazırlığı" "no-pi"
create_issue "[0.2] İskelet yapı" "Klasörler ve .gitignore oluştur.\n\nBitiş: tüm klasörler ve README'ler mevcut." "Faz 0: Repo hazırlığı" "no-pi"
create_issue "[0.3] LICENSE ve THIRD_PARTY.md" "MIT lisansı (onay ile), upstream lisansları doğrula.\n\nBitiş: LICENSE ve THIRD_PARTY.md mevcut, lisanslar doğrulanmış." "Faz 0: Repo hazırlığı" "no-pi,docs"
create_issue "[0.4] README iskeleti" "Amaç, sınırlar, yapı, durum. Ölçülmemiş rakam yok.\n\nBitiş: README.md mevcut ve dürüst." "Faz 0: Repo hazırlığı" "no-pi,docs"
create_issue "[0.5] CI" "GitHub Actions: shellcheck, ruff, markdown link kontrolü.\n\nBitiş: CI workflow dosyası mevcut." "Faz 0: Repo hazırlığı" "no-pi"
create_issue "[0.6] Issue şablonları ve milestone'lar" "4 milestone, görev başına issue, etiketler.\n\nBitiş: GitHub'da milestone ve issue'lar görünür." "Faz 0: Repo hazırlığı" "no-pi"

# Faz 1
create_issue "[1.1] runtime/build.sh" "llama.cpp sabit commit'e pinli, iki build: baseline ve native.\n\nBitiş: temiz Pi OS'te iki binary üretir." "Faz 1: Runtime ve benchmark" "needs-pi"
create_issue "[1.2] scripts/sysinfo.sh" "Sistem bilgisi JSON olarak.\n\nBitiş: Pi'de çalışır, JSON çıktı verir." "Faz 1: Runtime ve benchmark" "needs-pi"
create_issue "[1.3] bench/run.py" "Benchmark matrisi: model × quant × thread × context, 5 tekrar.\n\nBitiş: CSV ve Markdown tablo üretir." "Faz 1: Runtime ve benchmark" "needs-pi,bench"
create_issue "[1.4] bench/quality.py" "Perplexity ve sabit görev seti.\n\nBitiş: kalite raporunu üretir." "Faz 1: Runtime ve benchmark" "needs-pi,bench"
create_issue "[1.5] bench/models.yaml" "Model listesi, boyut, quant, SHA256.\n\nBitiş: model dosyası sürümlü." "Faz 1: Runtime ve benchmark" "no-pi,bench"
create_issue "[1.6] İlk ölçüm turu" "Pi 5'te matris çalıştır, findings/01-baseline.md yaz.\n\nBitiş: SUMMARY.md gerçek ölçümlerle dolu." "Faz 1: Runtime ve benchmark" "needs-pi,bench"

# Faz 2
create_issue "[2.1] tune/ betikleri" "Her ayar ayrı script, apply ve revert.\n\nBitiş: scriptler idempotent, revert çalışıyor." "Faz 2: Ayar ve servis" "needs-pi,tune"
create_issue "[2.2] Ayar ölçümü" "Her ayar için önce/sonra benchmark.\n\nBitiş: findings/02-tuning.md dürüst sonuçlarla dolu." "Faz 2: Ayar ve servis" "needs-pi,tune,bench"
create_issue "[2.3] serve/ systemd birimi" "llama-server servisi, kurulum ve kaldırma.\n\nBitiş: systemd servisi çalışıyor." "Faz 2: Ayar ve servis" "needs-pi,serve"
create_issue "[2.4] Web UI ve API testi" "OpenAI uyumlu endpoint smoke testi.\n\nBitiş: smoke.sh geçiyor." "Faz 2: Ayar ve servis" "needs-pi,serve"
create_issue "[2.5] Router (opsiyonel)" "Hibrit router, varsayılan kapalı, birim testleri.\n\nBitiş: router kapalıyken yerel, açıkken fallback çalışıyor." "Faz 2: Ayar ve servis" "no-pi,serve"
create_issue "[2.6] Tek komut kurulum" "install.sh: build, servis, model indirme.\n\nBitiş: temiz Pi OS'te uçtan uca çalışıyor." "Faz 2: Ayar ve servis" "needs-pi"

# Faz 3
create_issue "[3.1] Çekirdek tasarım notu" "docs/engine-design.md yazılır.\n\nBitiş: tasarım dokümanı mevcut." "Faz 3: Kendi çekirdek" "no-pi,engine,docs"
create_issue "[3.2] Referans matvec ve birim testleri" "Taşınabilir C, x86'da da çalışır.\n\nBitiş: testler geçiyor." "Faz 3: Kendi çekirdek" "no-pi,engine"
create_issue "[3.3] NEON/dotprod çekirdeği" "ARM dotprod ile Q4_0 matvec.\n\nBitiş: sonuç referansla eşleşiyor." "Faz 3: Kendi çekirdek" "needs-pi,engine"
create_issue "[3.4] Mikro-benchmark" "Çekirdek tek başına ve llama.cpp ile kıyas.\n\nBitiş: sonuç tabloya giriyor." "Faz 3: Kendi çekirdek" "needs-pi,engine,bench"
create_issue "[3.5] BitNet sütunu" "BitNet ARM yolu benchmark matrisine eklenir.\n\nBitiş: BitNet sütunu tabloda." "Faz 3: Kendi çekirdek" "needs-pi,engine,bench"
create_issue "[3.6] findings/03-engine.md" "Dürüst sonuç yazılır.\n\nBitiş: bulgular dosyası mevcut." "Faz 3: Kendi çekirdek" "needs-pi,engine,docs"

echo ""
echo "=== Tamamlandı ==="
