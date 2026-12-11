<p align="center">
  <img src="assets/icon.png" width="128" alt="Gıcırt ikonu">
</p>

<h1 align="center">Gıcırt</h1>

<p align="center">MacBook'una vur, tokat sesiyle cevap versin. Ekranı oynat, eski kapı gibi gıcırdasın.</p>

<p align="center"><a href="README.md">English</a></p>

---

Gıcırt, Apple Silicon MacBook'lardaki hareket sensörünü ve ekran açısı sensörünü kullanarak ses çalar. Menü çubuğunda durur.

## İndir

[Releases](../../releases) sayfasından son `.dmg` dosyasını indir, Gıcırt'ı Uygulamalar klasörüne sürükle ve aç.

macOS 12 veya üstü olan Apple Silicon MacBook'larda çalışır. Açılışta şifreni ister, çünkü macOS sensörü sadece yönetici yetkisiyle okumaya izin veriyor.

## Kaynak koddan çalıştır

```bash
git clone https://github.com/LatifY/gicirt.git
cd gicirt
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

`slaps/` ve `creaking/` klasörlerine kendi `.mp3` dosyalarını koyabilirsin.

Uygulamayı kendin derlemek için: `./scripts/build.sh`

## Emeği geçen

**Latif** tarafından yapıldı. MIT lisanslı.
