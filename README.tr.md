<p align="center">
  <img src="assets/icon.png" width="128" alt="Gıcırt ikonu">
</p>

<h1 align="center">Gıcırt</h1>

<p align="center">MacBook'una tokat at, o da sana tokat sesiyle cevap versin. Ekranı yavaşça aç, eski kapı gibi gıcırdasın.</p>

<p align="center"><a href="README.md">English</a></p>

---

Apple Silicon MacBook'ların içinde Apple'ın pek bahsetmediği bir hareket sensörü (ivmeölçer) ve ekran açısı sensörü var. Gıcırt ikisini de okuyup ses çalıyor:

- **Tokat**: Bilgisayara vurduğunda ya da tokat attığında rastgele bir tokat sesi çalar.
- **Gıcırtı**: Ekranı açıp kapattığında kapı gıcırtısı duyarsın. Hızlı hareket ettirirsen ses de hızlanır, durursan durur.

Uygulama sağ üstteki menü çubuğunda duruyor, ayarlar için de küçük bir penceresi var. Terminale gerek yok.

## Benim Mac'imde çalışır mı?

Sadece ivmeölçeri olan Apple Silicon **MacBook**'larda çalışır. iMac, Mac mini, Mac Studio ve Intel Mac'lerde bu sensör yok. Bunu kendin kontrol etmene gerek yok, uygulama açılırken bakıyor ve sensör yoksa sana söylüyor.

macOS 12 veya daha yenisi gerekiyor.

## İndirme ve açma

1. [Releases](../../releases) sayfasından en son `Gicirt-x.x.x.dmg` dosyasını indir.
2. dmg'yi aç, **Gıcırt**'ı **Uygulamalar** (Applications) klasörüne sürükle.
3. Uygulamalar klasöründen aç.

Uygulama Apple tarafından imzalanmış ve onaylanmış (notarized), yani diğer uygulamalar gibi direkt açılır.

### Neden şifremi istiyor?

macOS hareket sensörünü sadece yönetici yetkisiyle çalışan programların okumasına izin veriyor, bunun başka yolu yok. O yüzden Gıcırt açılırken bir kere şifreni istiyor, sadece sensörü okuyan küçük bir yardımcı başlatıyor ve verileri uygulamaya gönderiyor. Gıcırt'tan çıkınca o yardımcı da kapanıyor. Şifre ekranını iptal edersen penceredeki **Try Again** butonuyla istediğin zaman tekrar deneyebilirsin.

## Kullanım

Açıldıktan sonra ekranın sağ üstünde küçük bir laptop ikonu göreceksin. Tıklayınca şunlar var:

- **Slap Sounds** ve **Lid Creak**: tokat ve gıcırtı seslerini ayrı ayrı açıp kapatır
- **Volume**: ses seviyesi
- **Sensitivity**: hassasiyet (Low / Normal / High). Klavyede yazarken ses çıkıyorsa Low yap. Çok sert vurman gerekiyorsa High yap.
- **Play Test Sound**: sesi denemek için
- **Show Window**: küçük pencereyi geri getirir
- **Quit**: çıkış

Pencereyi kapatmak uygulamayı kapatmaz, menü çubuğunda çalışmaya devam eder. Ayarların bir sonraki açılışta da aynı kalır.

## Kaynak koddan çalıştırma

Python kodunu direkt çalıştırmak istersen:

```bash
git clone https://github.com/LatifY/gicirt.git
cd gicirt
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Artık `sudo` gerekmiyor, uygulama indirilen sürümdeki gibi şifreyi kendisi istiyor.

### Kendi seslerini kullanmak

Bu klasörlere istediğin `.mp3` dosyalarını koy ve uygulamayı yeniden başlat:

- `slaps/` vurma sesleri
- `creaking/` ekran sesleri

### Uygulamayı kendin derlemek

Apple Silicon bir Mac'te:

```bash
./scripts/build.sh
```

Bu komut temiz bir sanal ortam kurar, PyInstaller ile `dist/Gıcırt.app`'i oluşturur ve dmg yapar. Belirli bir Python kullanmak istersen `PYTHON=/python/yolu ./scripts/build.sh` şeklinde çalıştır.

Bu şekilde derlenen uygulama imzasız olur, başka bir Mac'te ilk açılışta engellenir. Sağ tık → Aç, ya da Sistem Ayarları → Gizlilik ve Güvenlik → Yine de Aç ile açabilirsin.

### İmzalama ve notarization

Apple Developer hesabın ve anahtar zincirinde **Developer ID Application** sertifikan varsa, önce notary girişini bir kere kaydet:

```bash
xcrun notarytool store-credentials gicirt --apple-id sen@ornek.com --team-id TEAMID
```

Sonra şöyle derle:

```bash
SIGN_IDENTITY="Developer ID Application: Adın Soyadın (TEAMID)" NOTARY_PROFILE=gicirt ./scripts/build.sh
```

`dist/` içindeki dmg imzalı, onaylı ve yüklemeye hazır olur.

### GitHub'da release

`v1.0.0` gibi bir tag gönderdiğinde dmg GitHub'da derlenip release'e eklenir. Orada da imzalanması için repo ayarlarından şu secret'ları ekle:

| Secret | İçine ne yazılacak |
| --- | --- |
| `MACOS_CERT_P12` | Developer ID Application sertifikanın .p12 hali, base64 ile (`base64 -i cert.p12 \| pbcopy`) |
| `MACOS_CERT_PASSWORD` | .p12'yi dışa aktarırken koyduğun şifre |
| `APPLE_ID` | Apple ID e-postan |
| `APPLE_TEAM_ID` | developer.apple.com'daki Team ID'n |
| `APPLE_APP_PASSWORD` | account.apple.com'dan aldığın uygulamaya özel şifre |

Bunlar olmadan da release derlenir, sadece imzasız olur.

## Bir şey çalışmıyorsa

- **Vurunca bir şey olmuyor**: Pencerede durumun *Listening* yazdığına bak. Yazıyorsa hassasiyeti High yap.
- **Yazı yazarken ses çıkıyor**: Hassasiyeti Low yap.
- **"No motion sensor found" diyor**: Mac'inde sensör yok, maalesef.
- **Durum "Sensor error" diyor**: Hatayı görmek için yazının üstüne gel, sonra Try Again'e bas.

## Emeği geçen

**Latif** tarafından yapıldı.

Sensör [macimu](https://pypi.org/project/macimu/) ile okunuyor, sesler PyObjC üzerinden AVFoundation ile çalıyor.

MIT lisanslı, detaylar için [LICENSE](LICENSE).
