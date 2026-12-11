<p align="center">
  <img src="assets/icon.png" width="128" alt="Gıcırt icon">
</p>

<h1 align="center">Gıcırt</h1>

<p align="center">Slap your MacBook and it slaps back. Move the lid and it creaks like an old door.</p>

<p align="center"><a href="README.tr.md">Türkçe</a></p>

---

Gıcırt uses the motion sensor and lid angle sensor inside Apple Silicon MacBooks to play sounds. It sits in your menu bar.

## Download

Get the latest `.dmg` from [Releases](../../releases), drag Gıcırt into Applications and open it.

Works on Apple Silicon MacBooks with macOS 12 or newer. It asks for your password on launch because macOS only lets admin processes read the motion sensor.

## Run from source

```bash
git clone https://github.com/LatifY/gicirt.git
cd gicirt
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

You can put your own `.mp3` files in `slaps/` and `creaking/`.

To build the app yourself: `./scripts/build.sh`

## Credits

Made by **Latif**. MIT licensed.
