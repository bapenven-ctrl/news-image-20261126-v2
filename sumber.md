# sumber.md — news-image-20261126-v2

## entry.png
Dibangun di sesi build V2 27 Nov 2026 oleh `compose-v2.py` (ada di repo ini):
seluruh ilustrasi digambar dengan kode (PIL) dari brief peristiwa — tanpa
generator gambar, tanpa memakai gambar entry pesaing atau karya berhak cipta
sebagai masukan. Teks diset oleh kode komposisi yang sama, dengan font Noto
Serif / Noto Sans (SIL Open Font License) yang terpasang di sistem build.
`compose-v2.py` dapat menjalankan ulang render bila font Noto dan
`data/peta-ne110m.json` tersedia. V2 dibangun dari nol sebagai jawaban atas
rank dev V1 (#1977/24.640): 13 ilustrasi digambar ulang sebagai adegan
spesifik dengan suhu warna berbeda per kartu.

## Peta
`data/peta-ne110m.json` — Natural Earth 1:110m, domain publik
(naturalearthdata.com/about/terms-of-use). Sumber: https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson

## Berita
39 cerita berita dunia Kamis 26 November 2026 (UTC), diriset dari sumber
primer: Reuters, AP, BBC, Al Jazeera, France 24, Euronews, The Guardian,
CBC, NPR, CNBC. Detail per cerita (sumber + status + tanggal verifikasi)
ada di berkas kerja `isi.md` di luar repo ini.
