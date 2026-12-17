# Vendor Files

Download the pretrained FontMimic checkpoints and extract them into this directory.

Source (from the FontMimic README):
- Google Drive: https://drive.google.com/drive/folders/1g0N-G40FCwub-0kV3bFwkoFn0zQJ4sqd?usp=sharing
- Baidu Netdisk: https://pan.baidu.com/s/16Yv6bqvLe3aNgMN6CxTZzQ?pwd=gyhk (code: `gyhk`)

Download both folders as zip files (`font_generator` and `style_encoder`) and extract them here:

```sh
unzip -d . font_generator-*.zip
unzip -d . style_encoder-*.zip
```

Expected layout:

```text
vendor/
  font_generator/epoch_0200.pt
  font_generator/resolved_config.yaml
  style_encoder/epoch_0070.pt
```

Also clone the upstream FontMimic code into `vendor/FontMimic`:

```sh
git clone --depth 1 https://github.com/HCRJKF2/FontMimic.git FontMimic
```
