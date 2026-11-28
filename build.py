#!/usr/bin/env python3
"""Generator website statis ERS Subaru Jakarta.

Membaca data/content.json dan menulis halaman HTML statis ke dist/.
Tidak membutuhkan Node.js, database, atau framework: hanya Python 3 stdlib.
Penggunaan: python3 build.py [--base /subaru] [--out dist]
"""
import argparse
import hashlib
import html
import json
import shutil
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
JAKARTA = ZoneInfo("Asia/Jakarta")


def esc(value):
    return html.escape(str(value), quote=True)


def format_idr(value):
    return "Rp" + f"{int(value):,}".replace(",", ".")


def wa_link(number, message):
    return f"https://wa.me/{number}?text={quote(message)}"


def format_date_id(iso):
    months = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]
    d = date.fromisoformat(iso)
    return f"{d.day} {months[d.month - 1]} {d.year}"


class Site:
    def __init__(self, data, base):
        self.data = data
        self.site = data["site"]
        self.base = base.rstrip("/")  # mis. /subaru ; kosong untuk root
        self.origin = "https://ers-corp.my.id"

    def url(self, path=""):
        return f"{self.base}/{path}" if path else f"{self.base}/"

    def canonical(self, path=""):
        return self.origin + self.url(path)

    def wa(self, message):
        return wa_link(self.site["whatsapp"], message)

    def asset_url(self, path):
        digest = hashlib.md5((ROOT / path).read_bytes()).hexdigest()[:8]
        return f"{self.url(path)}?v={digest}"

    def media_url(self, path, absolute=False):
        value = str(path or "")
        if not value or value.startswith(("http://", "https://", "data:")):
            return value
        url = value if value.startswith("/") else self.url(value)
        return self.origin + url if absolute else url

    def nav(self, current):
        items = [
            ("", "Beranda"),
            ("model/", "Model"),
            ("harga/", "Harga"),
            ("promo/", "Promo"),
            ("teknologi/", "Teknologi"),
            ("berita/", "Berita"),
            ("tentang/", "Tentang"),
            ("kontak/", "Kontak"),
        ]
        links = []
        for path, label in items:
            current_attr = ' aria-current="page"' if path == current else ""
            links.append(f'<a href="{esc(self.url(path))}"{current_attr}>{esc(label)}</a>')
        return "\n".join(links)

    def layout(self, title, description, path, body, current=None, json_ld=None, og_image=None):
        s = self.site
        if current is None:
            current = path
        popup = self.data.get("popup", {})
        popup_cfg = {
            "enabled": bool(popup.get("enabled")),
            "image": self.media_url(popup.get("image", "")),
            "title": popup.get("title", ""),
            "text": popup.get("text", ""),
            "ctaLabel": popup.get("ctaLabel", "Chat WhatsApp"),
            "ctaHref": self.wa(popup.get("ctaMessage", "Halo Mas Erik, saya ingin informasi Subaru.")),
        }
        ld = ""
        if json_ld:
            ld = '<script type="application/ld+json">' + json.dumps(json_ld, ensure_ascii=False) + "</script>"
        og_img = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
        social_links = "".join(
            f'<li><a href="{esc(item["url"])}" rel="noopener" target="_blank">{esc(item["label"])}</a></li>'
            for item in s.get("social", [])
        )
        return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(self.canonical(path))}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(self.canonical(path))}">
{og_img}
<link rel="stylesheet" href="{esc(self.asset_url('assets/style.css'))}">
{ld}
</head>
<body>
<a class="skip" href="#konten">Lewati ke konten</a>
<div class="topbar"><div class="wrap">
<span>{esc(s['dealer'])} &middot; Jakarta Barat</span>
<a href="{esc(self.wa('Halo Mas Erik, saya ingin informasi Subaru.'))}" rel="noopener" target="_blank">WhatsApp {esc(s['phoneDisplay'])}</a>
</div></div>
<header class="site-header"><div class="wrap">
<a class="brand" href="{esc(self.url())}"><strong>{esc(s['name'])}</strong><span>{esc(s['salesName'])}</span></a>
<button class="nav-toggle" type="button" aria-expanded="false" aria-label="Buka menu">Menu</button>
<nav class="main-nav" aria-label="Navigasi utama">
{self.nav(current)}
</nav>
</div></header>
<main id="konten">
{body}
</main>
<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div>
<h3>{esc(s['name'])}</h3>
<p>{esc(s['salesName'])}<br>{esc(s['dealer'])}<br>{esc(s['address'])}</p>
<p><a href="{esc(self.wa('Halo Mas Erik, saya ingin informasi Subaru.'))}" rel="noopener" target="_blank">WhatsApp {esc(s['phoneDisplay'])}</a></p>
</div>
<div>
<h3>Halaman</h3>
<ul class="footer-links">
<li><a href="{esc(self.url('model/'))}">Model Subaru</a></li>
<li><a href="{esc(self.url('harga/'))}">Daftar Harga</a></li>
<li><a href="{esc(self.url('promo/'))}">Promo</a></li>
<li><a href="{esc(self.url('teknologi/'))}">Teknologi Subaru</a></li>
<li><a href="{esc(self.url('kontak/'))}">Kontak &amp; Test Drive</a></li>
</ul>
</div>
<div>
<h3>Ikuti Kami</h3>
<ul class="footer-links">
{social_links}
<li><a href="{esc(s['mapsUrl'])}" rel="noopener" target="_blank">Petunjuk Arah Showroom</a></li>
<li><a href="{esc(self.url('privasi/'))}">Kebijakan Privasi</a></li>
</ul>
</div>
</div>
<p class="disclaimer">{esc(s['disclaimer'])}</p>
</div></footer>
<a class="wa-float" href="{esc(self.wa('Halo Mas Erik, saya ingin informasi Subaru.'))}" rel="noopener" target="_blank">Chat WhatsApp</a>
<script type="application/json" id="popup-data">{json.dumps(popup_cfg, ensure_ascii=False)}</script>
<script src="{esc(self.asset_url('assets/app.js'))}" defer></script>
</body>
</html>
"""

    # ---------- komponen ----------
    def model_card(self, vehicle):
        s = self.site
        start_price = min(v["price"] for v in vehicle["variants"])
        msg = f"Halo Mas Erik, saya ingin mengetahui informasi harga dan promo Subaru {vehicle['name']}. Mohon informasinya. Terima kasih."
        return f"""<article class="model-card" data-category="{esc(vehicle['category'])}">
<div class="car-frame"><img src="{esc(self.media_url(vehicle['image']))}" alt="{esc(vehicle['imageAlt'])}" loading="lazy"></div>
<div class="body">
<span class="cat">{esc(vehicle['category'])}</span>
<h3><a href="{esc(self.url('model/' + vehicle['slug'] + '/'))}">{esc(vehicle['name'])}</a></h3>
<p>{esc(vehicle['tagline'])}</p>
<div class="price-block"><span>Harga mulai ({esc(s['priceRegion'])})</span><strong>{esc(format_idr(start_price))}</strong></div>
<div class="actions">
<a class="btn" href="{esc(self.url('model/' + vehicle['slug'] + '/'))}">Lihat Detail</a>
<a class="btn secondary" href="{esc(self.wa(msg))}" rel="noopener" target="_blank">Tanya via WhatsApp</a>
</div>
</div>
</article>"""

    def consultant_block(self, heading="Konsultasi dengan Mas Erik"):
        s = self.site
        return f"""<div class="consultant">
<img src="{esc(self.url('assets/erik.jpg'))}" alt="Mas Erik, sales consultant Subaru di Plaza Subaru Kebon Jeruk" width="900" height="900">
<div>
<h2>{esc(heading)}</h2>
<p>Saya Erik, sales consultant Subaru di {esc(s['dealer'])}. Saya membantu Anda memilih model, memahami harga dan program yang berlaku, serta mengatur jadwal test drive.</p>
<ul class="info-list">
<li><strong>Nama</strong>{esc(s['salesName'])}</li>
<li><strong>Dealer</strong>{esc(s['dealer'])}</li>
<li><strong>Telepon / WhatsApp</strong>{esc(s['phoneDisplay'])}</li>
<li><strong>Alamat</strong>{esc(s['address'])}</li>
</ul>
<div class="cta-row">
<a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin konsultasi Subaru.'))}" rel="noopener" target="_blank">Chat WhatsApp</a>
<a class="btn secondary" href="{esc(s['mapsUrl'])}" rel="noopener" target="_blank">Petunjuk Arah</a>
</div>
</div>
</div>"""

    def test_drive_form(self, selected=""):
        options = ['<option value="">Pilih model</option>']
        for v in self.data["vehicles"]:
            sel = " selected" if v["name"] == selected else ""
            options.append(f'<option value="{esc(v["name"])}"{sel}>{esc(v["name"])}</option>')
        return f"""<form class="composer" data-wa-form data-wa-kind="test-drive" data-wa-number="{esc(self.site['whatsapp'])}">
<label>Model
<select name="model">{''.join(options)}</select>
</label>
<label>Tanggal yang diinginkan
<input type="date" name="date">
</label>
<label>Nama Anda (opsional)
<input type="text" name="name" autocomplete="name">
</label>
<button class="btn wa" type="submit">Kirim via WhatsApp</button>
<p class="note">Pesan ini adalah permintaan jadwal. Test drive dinyatakan tersedia setelah dikonfirmasi oleh Mas Erik melalui WhatsApp.</p>
</form>"""

    # ---------- halaman ----------
    def page_home(self):
        s = self.site
        hero = self.data["hero"]
        models = "\n".join(self.model_card(v) for v in self.data["vehicles"])
        tech = "\n".join(
            f"""<article class="tech-item"><h3><a href="{esc(self.url('teknologi/' + t['slug'] + '/'))}">{esc(t['title'])}</a></h3><p>{esc(t['summary'])}</p></article>"""
            for t in self.data["technology"]
        )
        articles = "\n".join(self.article_card(a) for a in self.data["articles"][:3])
        active_promos = self.active_promotions()
        promo_section = ""
        if active_promos:
            cards = "\n".join(self.promo_card(p) for p in active_promos)
            promo_section = f"""<section class="block"><div class="wrap">
<h2 class="section-title">Promo yang Berlaku</h2>
<p class="section-lead">Program pembelian yang sedang berjalan. Syarat dan ketentuan berlaku.</p>
<div class="grid two">{cards}</div>
</div></section>"""
        body = f"""<section class="hero"><div class="wrap">
<div>
<h1>{esc(hero['title'])}</h1>
<p>{esc(hero['description'])}</p>
<div class="hero-actions">
<a class="btn wa" href="{esc(self.wa(hero['primaryCtaMessage']))}" rel="noopener" target="_blank">{esc(hero['primaryCtaLabel'])}</a>
<a class="btn secondary" href="{esc(self.url(hero['secondaryCtaHref']))}">{esc(hero['secondaryCtaLabel'])}</a>
</div>
</div>
<div class="car-frame"><img src="{esc(self.media_url(hero['image']))}" alt="{esc(hero['imageAlt'])}" fetchpriority="high"></div>
</div></section>
<section class="block"><div class="wrap">
<h2 class="section-title">Model Subaru</h2>
<p class="section-lead">Lini model Subaru yang tersedia di Indonesia. Harga adalah {esc(s['priceRegion'])} per {esc(format_date_id(s['priceVerifiedDate']))}.</p>
<div class="grid models">{models}</div>
</div></section>
{promo_section}
<section class="block soft"><div class="wrap">
<h2 class="section-title">Teknologi Subaru</h2>
<p class="section-lead">Karakter engineering yang membedakan Subaru dari kendaraan lain.</p>
<div class="grid two">{tech}</div>
</div></section>
<section class="block"><div class="wrap">
<h2 class="section-title">Berita &amp; Panduan</h2>
<p class="section-lead">Informasi dan panduan seputar Subaru.</p>
<div class="grid three">{articles}</div>
</div></section>
<section class="block soft"><div class="wrap">
{self.consultant_block()}
</div></section>"""
        ld = {
            "@context": "https://schema.org",
            "@type": "AutoDealer",
            "name": s["dealer"],
            "url": self.canonical(),
            "telephone": "+" + s["whatsapp"],
            "address": {"@type": "PostalAddress", "streetAddress": s["address"], "addressLocality": "Jakarta Barat", "addressCountry": "ID"},
            "employee": {"@type": "Person", "name": s["salesName"]},
        }
        return self.layout(
            "Dealer Subaru Jakarta — Harga, Promo & Test Drive | Mas Erik",
            "Info model, harga OTR Jabodetabek, promo, dan test drive Subaru di Plaza Subaru Kebon Jeruk bersama Mas Erik. Crosstrek, Forester, Outback, BRZ, WRX, dan WRX Wagon.",
            "", body, json_ld=ld, og_image=hero["image"])

    def page_models(self):
        s = self.site
        cats = ["semua"] + sorted({v["category"] for v in self.data["vehicles"]})
        buttons = "".join(
            f'<button type="button" data-filter="{esc(c)}" aria-pressed="{"true" if c == "semua" else "false"}">{"Semua" if c == "semua" else esc(c)}</button>'
            for c in cats
        )
        models = "\n".join(self.model_card(v) for v in self.data["vehicles"])
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Model Subaru</h1>
<p class="section-lead">Enam model Subaru yang tersedia di Indonesia. Harga mulai adalah {esc(s['priceRegion'])} per {esc(format_date_id(s['priceVerifiedDate']))} dan dapat berubah.</p>
<div class="filter-bar" data-filter-bar>{buttons}</div>
<div class="grid models">{models}</div>
</div></section>"""
        return self.layout(
            "Model Subaru Indonesia — Harga Mulai & Spesifikasi | Mas Erik",
            "Daftar model Subaru Indonesia: Crosstrek, Forester, Outback, BRZ, WRX Sedan, dan WRX Wagon, lengkap dengan harga mulai OTR Jabodetabek.",
            "model/", body)

    def page_model_detail(self, vehicle):
        s = self.site
        start_price = min(v["price"] for v in vehicle["variants"])
        variant_rows = "\n".join(
            f'<tr><td>{esc(v["name"])}</td><td class="price">{esc(format_idr(v["price"]))}</td></tr>'
            for v in vehicle["variants"]
        )
        spec_rows = "\n".join(
            f'<tr><th scope="row">{esc(spec["label"])}</th><td>{esc(spec["value"])}</td></tr>'
            for spec in vehicle["specs"]
        )
        highlights = "\n".join(f"<li>{esc(h)}</li>" for h in vehicle["highlights"])
        msg = f"Halo Mas Erik, saya ingin mengetahui informasi harga dan promo Subaru {vehicle['name']}. Mohon informasinya. Terima kasih."
        body = f"""<div class="wrap">
<p class="breadcrumb"><a href="{esc(self.url())}">Beranda</a> / <a href="{esc(self.url('model/'))}">Model</a> / {esc(vehicle['name'])}</p>
<div class="detail-head">
<div class="car-frame"><img src="{esc(self.media_url(vehicle['image']))}" alt="{esc(vehicle['imageAlt'])}" fetchpriority="high"></div>
<div>
<h1>{esc(vehicle['name'])}</h1>
<p class="tagline">{esc(vehicle['tagline'])}</p>
<ul class="highlights">{highlights}</ul>
<div class="price-block"><span>Harga mulai ({esc(s['priceRegion'])}, {esc(format_date_id(s['priceVerifiedDate']))})</span><strong>{esc(format_idr(start_price))}</strong></div>
<div class="cta-row" style="margin-top:16px">
<a class="btn wa" href="{esc(self.wa(msg))}" rel="noopener" target="_blank">Tanya Harga &amp; Stok</a>
<a class="btn secondary" href="{esc(self.url('kontak/'))}">Jadwalkan Test Drive</a>
</div>
<p class="note" style="margin-top:12px">Tahun model, pilihan warna, dan ketersediaan stok dikonfirmasi melalui WhatsApp. Spesifikasi lengkap juga tersedia di <a href="{esc(vehicle['officialUrl'])}" rel="noopener" target="_blank">halaman resmi {esc(vehicle['name'])} di Subaru Indonesia</a>.</p>
</div>
</div>
</div>
<section class="block soft"><div class="wrap">
<h2 class="section-title">Tentang {esc(vehicle['name'])}</h2>
<p class="section-lead">{esc(vehicle['description'])}</p>
<div class="grid two">
<div>
<h3>Harga per Varian</h3>
<div class="table-scroll"><table>
<thead><tr><th>Varian</th><th class="price">Harga ({esc(s['priceRegion'])})</th></tr></thead>
<tbody>{variant_rows}</tbody>
</table></div>
<p class="note">Harga per {esc(format_date_id(s['priceVerifiedDate']))}, dapat berubah. Konfirmasi harga dan program yang berlaku melalui WhatsApp.</p>
</div>
<div>
<h3>Spesifikasi Utama</h3>
<div class="table-scroll"><table><tbody>{spec_rows}</tbody></table></div>
</div>
</div>
</div></section>
<section class="block"><div class="wrap">
<h2 class="section-title">Test Drive {esc(vehicle['name'])}</h2>
<p class="section-lead">Pilih tanggal yang Anda inginkan, lalu kirim permintaannya melalui WhatsApp.</p>
{self.test_drive_form(vehicle['name'])}
</div></section>"""
        ld = {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": vehicle["name"] if vehicle["name"].startswith("Subaru ") else f"Subaru {vehicle['name']}",
            "description": vehicle["description"],
            "image": vehicle["image"],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "IDR",
                "lowPrice": start_price,
                "highPrice": max(v["price"] for v in vehicle["variants"]),
            },
        }
        return self.layout(
            f"{vehicle['name'] if vehicle['name'].startswith('Subaru ') else 'Subaru ' + vehicle['name']} — Harga {format_idr(start_price)} & Spesifikasi | Mas Erik",
            f"Harga {vehicle['name'] if vehicle['name'].startswith('Subaru ') else 'Subaru ' + vehicle['name']} mulai {format_idr(start_price)} ({s['priceRegion']}), spesifikasi utama, dan test drive di Plaza Subaru Kebon Jeruk.",
            f"model/{vehicle['slug']}/", body, current="model/", json_ld=ld, og_image=vehicle["image"])

    def page_prices(self):
        s = self.site
        rows = []
        for vehicle in self.data["vehicles"]:
            for i, variant in enumerate(vehicle["variants"]):
                model_cell = f'<a href="{esc(self.url("model/" + vehicle["slug"] + "/"))}">{esc(vehicle["name"])}</a>' if i == 0 else ""
                rows.append(f'<tr><td>{model_cell}</td><td>{esc(variant["name"])}</td><td class="price">{esc(format_idr(variant["price"]))}</td></tr>')
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Daftar Harga Subaru</h1>
<p class="section-lead">Harga {esc(s['priceRegion'])} per {esc(format_date_id(s['priceVerifiedDate']))}. Harga dapat berubah; konfirmasi harga, stok, dan program yang berlaku melalui WhatsApp Mas Erik.</p>
<div class="table-scroll"><table>
<thead><tr><th>Model</th><th>Varian</th><th class="price">Harga</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table></div>
<div class="cta-row" style="margin-top:22px">
<a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin mengetahui daftar harga dan promo Subaru bulan ini.'))}" rel="noopener" target="_blank">Tanya Harga Bulan Ini</a>
<a class="btn secondary" href="{esc(self.url('model/'))}">Lihat Model</a>
</div>
</div></section>"""
        return self.layout(
            "Daftar Harga Subaru OTR Jabodetabek | Mas Erik",
            f"Daftar harga Subaru OTR Jabodetabek per {format_date_id(s['priceVerifiedDate'])}: Crosstrek, Forester, Outback, BRZ, WRX Sedan, dan WRX Wagon.",
            "harga/", body)

    def active_promotions(self):
        today = datetime.now(JAKARTA).date()
        active = []
        for promo in self.data.get("promotions", []):
            if promo.get("status") != "published":
                continue
            start = date.fromisoformat(promo["startDate"]) if promo.get("startDate") else date.min
            end = date.fromisoformat(promo["endDate"]) if promo.get("endDate") else date.max
            if start <= today <= end:
                active.append(promo)
        return active

    def promo_card(self, promo):
        msg = f"Halo Mas Erik, saya ingin informasi promo \"{promo['title']}\". Mohon informasinya. Terima kasih."
        period = ""
        if promo.get("startDate") and promo.get("endDate"):
            period = f"<p class=\"note\">Periode: {esc(format_date_id(promo['startDate']))} – {esc(format_date_id(promo['endDate']))}</p>"
        terms = f"<p class=\"note\">{esc(promo['terms'])}</p>" if promo.get("terms") else ""
        return f"""<article class="tech-item">
<h3>{esc(promo['title'])}</h3>
<p>{esc(promo['description'])}</p>
{period}{terms}
<div class="cta-row" style="margin-top:14px"><a class="btn wa" href="{esc(self.wa(msg))}" rel="noopener" target="_blank">Tanya Promo Ini</a></div>
</article>"""

    def page_promo(self):
        active = self.active_promotions()
        if active:
            content = '<div class="grid two">' + "\n".join(self.promo_card(p) for p in active) + "</div>"
        else:
            content = f"""<div class="empty">
<p>Program pembelian Subaru dapat berubah setiap bulan. Untuk mengetahui promo, skema kredit, dan program trade-in yang sedang berlaku, silakan hubungi Mas Erik melalui WhatsApp.</p>
<div class="cta-row"><a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin informasi promo dan program pembelian Subaru bulan ini.'))}" rel="noopener" target="_blank">Tanya Promo Bulan Ini</a></div>
</div>"""
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Promo Subaru</h1>
<p class="section-lead">Informasi program pembelian di {esc(self.site['dealer'])}. Promo yang telah berakhir tidak ditampilkan sebagai promo aktif.</p>
{content}
</div></section>
<section class="block soft"><div class="wrap">
<h2 class="section-title">Konsultasi Pembelian</h2>
<p class="section-lead">Mas Erik dapat membantu menjelaskan pilihan pembelian tunai maupun kredit, proses trade-in, dan jadwal test drive sesuai kebutuhan Anda.</p>
<div class="cta-row">
<a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin konsultasi pembelian Subaru.'))}" rel="noopener" target="_blank">Konsultasi via WhatsApp</a>
<a class="btn secondary" href="{esc(self.url('harga/'))}">Lihat Daftar Harga</a>
</div>
</div></section>"""
        return self.layout(
            "Promo Subaru Jakarta | Mas Erik — Plaza Subaru Kebon Jeruk",
            "Informasi promo dan program pembelian Subaru di Plaza Subaru Kebon Jeruk. Hubungi Mas Erik untuk program yang sedang berlaku.",
            "promo/", body)

    def page_technology(self):
        cards = "\n".join(
            f"""<article class="tech-item"><h3><a href="{esc(self.url('teknologi/' + t['slug'] + '/'))}">{esc(t['title'])}</a></h3><p>{esc(t['summary'])}</p></article>"""
            for t in self.data["technology"]
        )
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Teknologi Subaru</h1>
<p class="section-lead">Empat karakter engineering utama Subaru: Boxer Engine, Symmetrical AWD, EyeSight, dan Subaru Global Platform.</p>
<div class="grid two">{cards}</div>
</div></section>"""
        return self.layout(
            "Teknologi Subaru: Boxer, Symmetrical AWD & EyeSight | Mas Erik",
            "Penjelasan teknologi Subaru: Boxer Engine, Symmetrical All-Wheel Drive, EyeSight Driver Assist, dan Subaru Global Platform.",
            "teknologi/", body)

    def page_technology_detail(self, tech):
        paragraphs = "\n".join(f"<p>{esc(p)}</p>" for p in tech["body"])
        body = f"""<section class="block"><div class="wrap">
<p class="breadcrumb"><a href="{esc(self.url())}">Beranda</a> / <a href="{esc(self.url('teknologi/'))}">Teknologi</a> / {esc(tech['title'])}</p>
<div class="prose">
<h1>{esc(tech['title'])}</h1>
{paragraphs}
<div class="cta-row"><a class="btn secondary" href="{esc(self.url('model/'))}">Lihat Model Subaru</a></div>
</div>
</div></section>"""
        return self.layout(
            f"{tech['title']} — Teknologi Subaru | Mas Erik",
            tech["summary"],
            f"teknologi/{tech['slug']}/", body, current="teknologi/")

    def article_card(self, article):
        return f"""<article class="article-card">
<div class="car-frame"><img src="{esc(self.media_url(article['image']))}" alt="{esc(article['imageAlt'])}" loading="lazy"></div>
<p class="meta">{esc(article['category'])} &middot; {esc(format_date_id(article['date']))}</p>
<h3><a href="{esc(self.url('berita/' + article['slug'] + '/'))}">{esc(article['title'])}</a></h3>
<p>{esc(article['summary'])}</p>
</article>"""

    def page_news(self):
        cards = "\n".join(self.article_card(a) for a in self.data["articles"])
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Berita &amp; Panduan</h1>
<p class="section-lead">Artikel dan panduan seputar Subaru dari Mas Erik.</p>
<div class="grid three">{cards}</div>
</div></section>"""
        return self.layout(
            "Berita & Panduan Subaru | Mas Erik",
            "Artikel dan panduan seputar Subaru: tips test drive, teknologi Boxer dan AWD, serta panduan memilih model.",
            "berita/", body)

    def page_article_detail(self, article):
        paragraphs = "\n".join(f"<p>{esc(p)}</p>" for p in article["body"])
        body = f"""<section class="block"><div class="wrap">
<p class="breadcrumb"><a href="{esc(self.url())}">Beranda</a> / <a href="{esc(self.url('berita/'))}">Berita</a> / {esc(article['category'])}</p>
<div class="prose">
<h1>{esc(article['title'])}</h1>
<p class="meta note">{esc(article['category'])} &middot; {esc(format_date_id(article['date']))} &middot; {esc(self.site['salesName'])}</p>
<div class="car-frame" style="margin:18px 0"><img src="{esc(self.media_url(article['image']))}" alt="{esc(article['imageAlt'])}"></div>
{paragraphs}
<div class="cta-row"><a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin informasi Subaru.'))}" rel="noopener" target="_blank">Tanya via WhatsApp</a></div>
</div>
</div></section>"""
        ld = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": article["title"],
            "datePublished": article["date"],
            "author": {"@type": "Person", "name": self.site["salesName"]},
            "image": article["image"],
        }
        return self.layout(
            f"{article['title']} | Mas Erik Subaru",
            article["summary"],
            f"berita/{article['slug']}/", body, current="berita/", json_ld=ld, og_image=article["image"])

    def page_about(self):
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Tentang Mas Erik</h1>
<p class="section-lead">Sales consultant Subaru di {esc(self.site['dealer'])}, Jakarta Barat.</p>
{self.consultant_block('Mas Erik Subaru Jakarta')}
</div></section>
<section class="block soft"><div class="wrap">
<h2 class="section-title">Layanan Konsultasi</h2>
<div class="grid three">
<article class="tech-item"><h3>Konsultasi Model</h3><p>Bantuan memilih model dan varian Subaru sesuai kebutuhan penggunaan dan anggaran Anda.</p></article>
<article class="tech-item"><h3>Harga &amp; Pembelian</h3><p>Informasi harga, program yang berlaku, serta pilihan pembelian tunai maupun kredit.</p></article>
<article class="tech-item"><h3>Test Drive</h3><p>Pengaturan jadwal test drive di Plaza Subaru Kebon Jeruk melalui WhatsApp.</p></article>
</div>
</div></section>"""
        return self.layout(
            "Tentang Mas Erik — Sales Consultant Subaru Jakarta",
            "Mas Erik adalah sales consultant Subaru di Plaza Subaru Kebon Jeruk, Jakarta Barat. Konsultasi model, harga, dan test drive via WhatsApp 0895 4201 10010.",
            "tentang/", body)

    def page_contact(self):
        s = self.site
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Kontak &amp; Test Drive</h1>
<p class="section-lead">Hubungi Mas Erik untuk informasi model, harga, promo, dan jadwal test drive.</p>
<div class="grid two">
<div>
<h2 class="section-title">Showroom</h2>
<ul class="info-list">
<li><strong>Dealer</strong>{esc(s['dealer'])}</li>
<li><strong>Sales consultant</strong>{esc(s['salesName'])}</li>
<li><strong>Alamat</strong>{esc(s['address'])}</li>
<li><strong>WhatsApp</strong>{esc(s['phoneDisplay'])}</li>
</ul>
<div class="cta-row">
<a class="btn wa" href="{esc(self.wa('Halo Mas Erik, saya ingin informasi Subaru.'))}" rel="noopener" target="_blank">Chat WhatsApp</a>
<a class="btn secondary" href="{esc(s['mapsUrl'])}" rel="noopener" target="_blank">Petunjuk Arah</a>
</div>
<p class="note" style="margin-top:14px">Jam operasional showroom dapat dikonfirmasi melalui WhatsApp.</p>
</div>
<div>
<h2 class="section-title">Ajukan Test Drive</h2>
{self.test_drive_form()}
</div>
</div>
</div></section>"""
        return self.layout(
            "Kontak & Test Drive Subaru Jakarta | Mas Erik",
            "Kontak Mas Erik Subaru Jakarta di Plaza Subaru Kebon Jeruk. Ajukan test drive Subaru melalui WhatsApp 0895 4201 10010.",
            "kontak/", body)

    def page_privacy(self):
        body = f"""<section class="block"><div class="wrap">
<div class="prose">
<h1>Kebijakan Privasi</h1>
<p>Website ini adalah website personal sales consultant {esc(self.site['salesName'])} di {esc(self.site['dealer'])}. Website ini tidak mengumpulkan data pribadi melalui formulir server: tombol dan formulir di website ini mengarahkan Anda ke WhatsApp dengan pesan yang Anda kirim sendiri.</p>
<p>Informasi yang Anda sampaikan melalui WhatsApp digunakan untuk menanggapi pertanyaan Anda seputar model, harga, promo, dan jadwal test drive Subaru.</p>
<p>Website ini dapat menggunakan layanan pihak ketiga untuk pengiriman halaman, seperti Cloudflare. Untuk pertanyaan mengenai privasi, silakan hubungi Mas Erik melalui WhatsApp {esc(self.site['phoneDisplay'])}.</p>
</div>
</div></section>"""
        return self.layout(
            "Kebijakan Privasi | ERS Subaru Jakarta",
            "Kebijakan privasi website personal Mas Erik Subaru Jakarta.",
            "privasi/", body, current="")

    def page_404(self):
        body = f"""<section class="block"><div class="wrap">
<h1 class="section-title">Halaman Tidak Ditemukan</h1>
<p class="section-lead">Halaman yang Anda cari tidak tersedia. Silakan kembali ke beranda atau lihat daftar model Subaru.</p>
<div class="cta-row">
<a class="btn" href="{esc(self.url())}">Ke Beranda</a>
<a class="btn secondary" href="{esc(self.url('model/'))}">Lihat Model</a>
</div>
</div></section>"""
        return self.layout(
            "Halaman Tidak Ditemukan | ERS Subaru Jakarta",
            "Halaman yang Anda cari tidak ditemukan.",
            "404.html", body, current="")

    def sitemap(self):
        paths = ["", "model/", "harga/", "promo/", "teknologi/", "berita/", "tentang/", "kontak/", "privasi/"]
        paths += [f"model/{v['slug']}/" for v in self.data["vehicles"]]
        paths += [f"teknologi/{t['slug']}/" for t in self.data["technology"]]
        paths += [f"berita/{a['slug']}/" for a in self.data["articles"]]
        urls = "\n".join(f"<url><loc>{esc(self.canonical(p))}</loc></url>" for p in paths)
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
"""

    def robots(self):
        return f"""User-agent: *
Allow: {self.base}/
Disallow: {self.base}/admin/
Sitemap: {self.canonical('sitemap.xml')}
"""


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Build static ERS Subaru website")
    parser.add_argument("--base", default="/subaru", help="Base path publik (default /subaru)")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Direktori output")
    parser.add_argument("--data", default=str(ROOT / "data" / "content.json"), help="File data JSON")
    args = parser.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    site = Site(data, args.base)
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    write(out / "index.html", site.page_home())
    write(out / "model" / "index.html", site.page_models())
    for vehicle in data["vehicles"]:
        write(out / "model" / vehicle["slug"] / "index.html", site.page_model_detail(vehicle))
    write(out / "harga" / "index.html", site.page_prices())
    write(out / "promo" / "index.html", site.page_promo())
    write(out / "teknologi" / "index.html", site.page_technology())
    for tech in data["technology"]:
        write(out / "teknologi" / tech["slug"] / "index.html", site.page_technology_detail(tech))
    write(out / "berita" / "index.html", site.page_news())
    for article in data["articles"]:
        write(out / "berita" / article["slug"] / "index.html", site.page_article_detail(article))
    write(out / "tentang" / "index.html", site.page_about())
    write(out / "kontak" / "index.html", site.page_contact())
    write(out / "privasi" / "index.html", site.page_privacy())
    write(out / "404.html", site.page_404())
    write(out / "sitemap.xml", site.sitemap())
    write(out / "robots.txt", site.robots())

    assets_out = out / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    for asset in (ROOT / "assets").iterdir():
        if asset.is_file():
            shutil.copy2(asset, assets_out / asset.name)

    # Admin staging: editor lokal berbasis browser (ekspor content.json)
    admin_out = out / "admin"
    admin_out.mkdir(parents=True, exist_ok=True)
    for asset in (ROOT / "admin").iterdir():
        if asset.is_file():
            shutil.copy2(asset, admin_out / asset.name)
    shutil.copy2(Path(args.data), admin_out / "content.json")

    pages = sorted(str(p.relative_to(out)) for p in out.rglob("*.html"))
    print(f"Build selesai: {len(pages)} halaman HTML ke {out}")
    for page in pages:
        print(" -", page)


if __name__ == "__main__":
    main()
