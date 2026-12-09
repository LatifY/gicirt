<p align="center">
  <img src="assets/icon.png" width="128" alt="Gıcırt icon">
</p>

<h1 align="center">Gıcırt</h1>

<p align="center">Slap your MacBook and it slaps back. Open the lid slowly and it creaks like an old door.</p>

<p align="center"><a href="README.tr.md">Türkçe</a></p>

---

Apple Silicon MacBooks have a motion sensor and a lid angle sensor inside them that Apple doesn't really talk about. Gıcırt reads both of them and plays sounds:

- **Slaps**: tap or slap the laptop and it plays a random slap sound. Harder hits don't sound different (yet), it just reacts.
- **Lid creak**: move the screen and you hear a creaky door. Move it faster and the creak speeds up, stop and it stops.

It lives in your menu bar, with a small window for the settings. No terminal needed.

## Will it work on my Mac?

Only on Apple Silicon **MacBooks** that have the built-in accelerometer. iMacs, Mac minis, Mac Studios and Intel Macs don't have this sensor, so it won't work there. You don't have to figure this out yourself though, the app checks when it opens and tells you if your Mac doesn't have it.

You need macOS 12 or newer.

## Download and open

1. Go to the [Releases](../../releases) page and download the latest `Gicirt-x.x.x.dmg`.
2. Open the dmg and drag **Gıcırt** into **Applications**.
3. Open it from Applications.

The app is signed and notarized by Apple, so it opens like any other app.

### Why does it ask for my password?

macOS only lets admin processes read the motion sensor, there's no way around that. So when Gıcırt starts it asks for your password once, starts a tiny helper that only reads the sensor, and sends the numbers back to the app. When you quit Gıcırt the helper stops too. If you cancel the password prompt, you can hit **Try Again** in the window whenever you want.

## Using it

After it starts you'll see a small laptop icon at the top right of your screen. Click it and you get:

- **Slap Sounds** and **Lid Creak** to turn each one on or off
- a **Volume** slider
- **Sensitivity** (Low / Normal / High). If it goes off while you're typing, use Low. If you have to hit it really hard, use High.
- **Play Test Sound** to check your volume
- **Show Window** to bring back the small window
- **Quit**

Closing the window doesn't quit the app, it keeps running in the menu bar. Your settings are remembered between launches.

## Running from source

If you'd rather run the Python code directly:

```bash
git clone https://github.com/LatifY/gicirt.git
cd gicirt
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

You don't need `sudo` anymore, the app asks for the password itself like the downloaded version does.

### Using your own sounds

Put any `.mp3` files in these folders and restart the app:

- `slaps/` for hit sounds
- `creaking/` for lid sounds

### Building the app yourself

On an Apple Silicon Mac:

```bash
./scripts/build.sh
```

This makes a fresh virtual environment, builds `dist/Gıcırt.app` with PyInstaller and packs it into a dmg. If you want to use a specific Python, run it as `PYTHON=/path/to/python3 ./scripts/build.sh`.

A build like this isn't signed, so on another Mac it'll be blocked the first time. Right click → Open, or go to System Settings → Privacy & Security → Open Anyway.

### Signing and notarizing

If you have an Apple Developer account and a **Developer ID Application** certificate in your keychain, save your notary login once:

```bash
xcrun notarytool store-credentials gicirt --apple-id you@example.com --team-id TEAMID
```

Then build with:

```bash
SIGN_IDENTITY="Developer ID Application: Your Name (TEAMID)" NOTARY_PROFILE=gicirt ./scripts/build.sh
```

The dmg in `dist/` is then signed, notarized and stapled, ready to upload.

### Releases on GitHub

Pushing a tag like `v1.0.0` builds the dmg on GitHub and attaches it to a release. To have it signed and notarized there too, add these repository secrets:

| Secret | What goes in it |
| --- | --- |
| `MACOS_CERT_P12` | your Developer ID Application certificate exported as .p12, base64 encoded (`base64 -i cert.p12 \| pbcopy`) |
| `MACOS_CERT_PASSWORD` | the password you set when exporting the .p12 |
| `APPLE_ID` | your Apple ID email |
| `APPLE_TEAM_ID` | your team ID from developer.apple.com |
| `APPLE_APP_PASSWORD` | an app-specific password from account.apple.com |

Without them the release still gets built, just unsigned.

## Something's not working

- **Nothing happens when I slap it**: check that the status in the window says *Listening*. If it does, try High sensitivity.
- **It plays sounds when I type**: switch sensitivity to Low.
- **Says "No motion sensor found"**: your Mac doesn't have the sensor, sorry.
- **Status says "Sensor error"**: hover over the text to see the error, then hit Try Again.

## Credits

Made by **Latif**.

Reading the sensor is done with [macimu](https://pypi.org/project/macimu/), sounds go through AVFoundation via PyObjC.

MIT licensed, see [LICENSE](LICENSE).
