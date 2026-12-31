#!/usr/bin/env python3
"""tr-unslop A4 teknik rapor PDF üreticisi (sıfır harici Python bağımlılığı).

Temiz A4 baskı HTML/CSS ve vektörel SVG mimari diyagramını geçici dosyada
oluşturup yerel Edge veya Chrome headless üzerinden
`docs/tr-unslop-teknik-rapor.pdf` dosyasına basar.
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

KOK = pathlib.Path(__file__).resolve().parent.parent
CIKTI_PDF = KOK / "docs" / "tr-unslop-teknik-rapor.pdf"

TARAYICI_ADAYLARI: tuple[str, ...] = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge",
    "google-chrome",
    "chromium",
)

HTML_SABLON = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>tr-unslop v0.6.0 — Teknik Rapor</title>
<style>
  @page {
    size: A4;
    margin: 12mm 14mm 14mm 14mm;
    @bottom-left {
      content: "tr-unslop v0.6.0 · Teknik Rapor · MIT Lisansı";
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 7.2pt;
      color: #6B7280;
    }
    @bottom-right {
      content: "Sayfa " counter(page) " / " counter(pages);
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 7.2pt;
      color: #6B7280;
    }
  }
  @page :first {
    margin-top: 10mm;
    @bottom-left { content: "tr-unslop v0.6.0 · Teknik Rapor · MIT Lisansı"; font-family: "Segoe UI", Arial, sans-serif; font-size: 7.2pt; color: #6B7280; }
    @bottom-right { content: "Sayfa " counter(page) " / " counter(pages); font-family: "Segoe UI", Arial, sans-serif; font-size: 7.2pt; color: #6B7280; }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Segoe UI", "Inter", "DejaVu Sans", Arial, sans-serif;
    font-size: 8.6pt;
    line-height: 1.38;
    color: #161B22;
    background: #FFFFFF;
  }
  .cover {
    border-top: 4px solid #0F4C81;
    padding: 12px 0 10px 0;
    margin-bottom: 10px;
    border-bottom: 1px solid #D8DEE4;
  }
  .eyebrow {
    font-size: 7.4pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #0F4C81;
    text-transform: uppercase;
    margin-bottom: 4px;
  }
  h1.title {
    font-size: 23pt;
    line-height: 1.1;
    margin: 0 0 6px 0;
    color: #0D1117;
    font-weight: 700;
  }
  .subtitle {
    font-size: 10.2pt;
    line-height: 1.36;
    color: #374151;
    margin: 0 0 9px 0;
    max-width: 98%;
  }
  .meta-row {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    font-size: 7.8pt;
    color: #4B5563;
  }
  .meta-row b { color: #161B22; }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 9px 0 10px 0;
    break-inside: avoid;
  }
  .kpi {
    background: #F5F4F0;
    border: 1px solid #E2E0D8;
    border-radius: 4px;
    padding: 7px 10px;
  }
  .kpi .val {
    font-size: 13.5pt;
    font-weight: 700;
    color: #0F4C81;
    line-height: 1.15;
  }
  .kpi .lbl {
    font-size: 7.2pt;
    color: #4B5563;
    margin-top: 2px;
  }
  h2 {
    font-size: 11.4pt;
    color: #0F4C81;
    margin: 12px 0 5px 0;
    padding-bottom: 2px;
    border-bottom: 1.5px solid #0F4C81;
    break-after: avoid;
  }
  h3 {
    font-size: 9.2pt;
    color: #161B22;
    margin: 8px 0 3px 0;
    break-after: avoid;
  }
  p { margin: 0 0 5.5px 0; text-align: left; }
  ul { margin: 3px 0 6px 16px; padding: 0; }
  li { margin-bottom: 2px; }
  .callout {
    background: #F5F4F0;
    border-left: 3px solid #0F4C81;
    padding: 6px 10px;
    margin: 7px 0 8px 0;
    font-size: 8.1pt;
    break-inside: avoid;
  }
  .callout.warn {
    background: #FDF7F2;
    border-left-color: #B45309;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 8px 0;
    font-size: 7.8pt;
    break-inside: avoid;
  }
  th, td {
    border: 1px solid #D8DEE4;
    padding: 4px 6px;
    text-align: left;
    vertical-align: top;
  }
  th {
    background: #EFF3F8;
    color: #0F3559;
    font-weight: 700;
  }
  tr:nth-child(even) td { background: #FAFBFD; }
  .center { text-align: center; }
  code {
    font-family: "Cascadia Code", Consolas, "DejaVu Sans Mono", monospace;
    font-size: 7.9pt;
    background: #F3F4F6;
    padding: 1px 3.5px;
    border-radius: 3px;
    color: #0F3559;
  }
  pre {
    font-family: "Cascadia Code", Consolas, "DejaVu Sans Mono", monospace;
    font-size: 7.2pt;
    line-height: 1.34;
    background: #F6F8FA;
    border: 1px solid #D8DEE4;
    border-radius: 4px;
    padding: 6px 9px;
    overflow-x: auto;
    margin: 4px 0 7px 0;
    break-inside: avoid;
    color: #161B22;
  }
  .formula-box {
    background: #F6F8FA;
    border: 1px solid #D0D7DE;
    border-radius: 4px;
    padding: 6px 10px;
    margin: 5px 0 8px 0;
    font-size: 8.2pt;
    break-inside: avoid;
  }
  .formula-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 3px 0;
    border-bottom: 1px dashed #D8DEE4;
  }
  .formula-row:last-child { border-bottom: none; }
  .formula-expr {
    font-family: "Cambria Math", "Segoe UI", Georgia, serif;
    font-size: 9.4pt;
    color: #0D1117;
  }
  .formula-note {
    font-size: 7.8pt;
    color: #4B5563;
  }
  .diagram-wrap {
    border: 1px solid #D8DEE4;
    border-radius: 4px;
    padding: 10px 8px 6px 8px;
    margin: 8px 0 11px 0;
    background: #FFFFFF;
    break-inside: avoid;
  }
  .caption {
    font-size: 7.6pt;
    color: #4B5563;
    text-align: center;
    margin-top: 4px;
  }
  .two-col {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    break-inside: avoid;
  }
  .card {
    border: 1px solid #D8DEE4;
    border-radius: 4px;
    padding: 8px 10px;
    background: #FFFFFF;
    break-inside: avoid;
  }
  .page-break { page-break-before: always; }
  .ref-list {
    font-size: 7.05pt;
    line-height: 1.3;
    margin: 0;
    padding-left: 15px;
    column-count: 1;
  }
  .ref-list li { margin-bottom: 2.2px; }
  .badge {
    display: inline-block;
    font-size: 7pt;
    font-weight: 700;
    padding: 1px 5px;
    border-radius: 3px;
    background: #EFF3F8;
    color: #0F4C81;
  }
  .badge.ok { background: #E6F4EA; color: #137333; }
  .badge.p0 { background: #FCE8E6; color: #B91C1C; }
  .toc {
    background: #FAFBFD;
    border: 1px solid #D8DEE4;
    border-radius: 4px;
    padding: 9px 13px;
    margin-top: 10px;
    font-size: 8.5pt;
    break-inside: avoid;
  }
  .toc-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 3px 18px;
    margin-top: 4px;
  }
  .bar-track {
    width: 100%;
    height: 10px;
    background: #E5E7EB;
    border-radius: 2px;
    overflow: hidden;
  }
  .bar-fill {
    height: 100%;
    background: #0F4C81;
  }
  .bar-fill.muted { background: #B45309; }
</style>
</head>
<body>

<!-- SAYFA 1: KAPAK VE YÖNETİCİ ÖZETİ -->
<div class="cover">
  <div class="eyebrow">Açık Kaynak Teknik Rapor · Türkçe Doğal Dil İşleme &amp; Agent Skill</div>
  <h1 class="title">tr-unslop</h1>
  <p class="subtitle">
    Türkçe metinlerdeki Yapay Zekâ Türkçesini (AI-slop), çeviri kokusunu, stilometrik
    tekdüzeleşmeyi ve TDK hatalarını tespit edip anlamı koruyarak onaran sıfır bağımlılıklı
    Python tarayıcı ve evrensel Agent Skill mimarisi.
  </p>
  <div class="meta-row">
    <span><b>Sürüm:</b> 0.6.0</span>
    <span><b>Tarih:</b> 31 Aralık 2026</span>
    <span><b>Yazar:</b> Mustafa Can Nacak</span>
    <span><b>Lisans:</b> MIT</span>
    <span><b>Depo:</b> github.com/mustafacannacak-ux/tr-unslop</span>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi">
    <div class="val">0</div>
    <div class="lbl">Zorunlu harici bağımlılık (saf Python 3.10+)</div>
  </div>
  <div class="kpi">
    <div class="val">%2,9</div>
    <div class="lbl">2022 öncesi insan yanlış alarm oranı (1/34)</div>
  </div>
  <div class="kpi">
    <div class="val">0,900</div>
    <div class="lbl">Kör gerçek-dünya kesinliği (Precision)</div>
  </div>
  <div class="kpi">
    <div class="val">33/33</div>
    <div class="lbl">Geçen birim testi · 6 bağlam profili</div>
  </div>
</div>

<h2>1. Yönetici Özeti</h2>
<p>
  Büyük dil modelleriyle üretilen Türkçe metinler; İngilizce sözdiziminden sızan sağa dallanan
  cümle iskeletleri, RLHF kaynaklı klişe sözcük yığılmaları (ör. <i>kritik bir rol oynamaktadır</i>,
  <i>geniş bir yelpaze</i>, <i>sadece X değil aynı zamanda Y</i>), mekanik cümle ritmi ve
  TDK noktalama hatalarıyla kolayca tekdüzeleşir. Buna karşılık yalnızca şaşkınlık (<i>perplexity</i>)
  temelli dedektörler sade yazan insan metinlerine yüksek yanlış alarm üretir (Liang vd., 2023).
</p>
<p>
  <code>tr-unslop</code> bu problemi iki katmanlı bir mimariyle çözer: <b>deterministik Tier-0
  tarayıcılar</b> metni değiştirmeden bağlama (register) duyarlı bulgular, 1-tabanlı konumlar ve
  normalize 0–100 puan üretir; ardından <b>editoryal onarım ve katmanlı korunum</b> (Tier-0 yapısal
  kontrol, isteğe bağlı <code>[morph]</code> ve SummaC-ZS <code>[nli]</code> katmanları ve
  FActScore esinli atomik iddia doğrulama) anlam kaymasını engeller.
</p>

<div class="callout">
  <b>Temel Tasarım İlkesi:</b> "Yanlış pozitif üreten kural kabul edilmez." Akademik makaledeki
  <code>-mAktAdIr</code> ve <code>bu bağlamda</code>, edebî anlatıdaki <code>âdeta</code> ve teknik
  metindeki <code>DC-DC dönüştürücü</code> gibi yerleşik kullanımlar bağlam profiline göre
  cezasız (<code>BILGI</code>) sayılır.
</div>

<div class="toc">
  <b>İçindekiler</b>
  <div class="toc-grid">
    <span>1. Yönetici Özeti</span>
    <span>5. Katmanlı Korunum ve FActScore</span>
    <span>2. İki Katmanlı Hibrit Mimari (SVG)</span>
    <span>6. Ampirik Değerlendirme ve Kör Derlem</span>
    <span>3. Dört Deterministik Tarayıcı Motoru</span>
    <span>7. Python API ve CLI Hızlı Kartı</span>
    <span>4. Puanlama Matematiği ve Bağlam Matrisi</span>
    <span>8. Bilimsel Kaynakça</span>
  </div>
</div>

<h2>2. İki Katmanlı Hibrit Mimari</h2>
<p>
  Girdi metni önce <code>tr_unslop/_prose.py</code> tarafından ofsetleri ve satır sonlarını
  koruyarak maskelenir; kod blokları, satır içi kod, URL'ler, başlıklar, tablolar ve dengeli
  tırnak içindeki doğrudan alıntılar (<code>&ge; 4</code> sözcük) tarama dışında bırakılır.
  <code>"AI"</code>, <code>"YZ"</code> gibi kısa terim tırnakları arasındaki metin yutulmaz.
</p>

<div class="diagram-wrap">
  <svg viewBox="0 0 740 218" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="tr-unslop mimari akış diyagramı">
    <defs>
      <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#0F4C81"/>
      </marker>
    </defs>
    <!-- Input -->
    <rect x="10" y="76" width="108" height="62" rx="5" fill="#F5F4F0" stroke="#0F4C81" stroke-width="1.5"/>
    <text x="64" y="101" text-anchor="middle" font-family="Segoe UI, Arial" font-size="10.5" font-weight="700" fill="#161B22">Türkçe Taslak</text>
    <text x="64" y="117" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.5" fill="#4B5563">Metin / Dosya /</text>
    <text x="64" y="129" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.5" fill="#4B5563">stdin / Çoklu CLI</text>

    <!-- Prose Masking -->
    <rect x="142" y="68" width="120" height="78" rx="5" fill="#EFF3F8" stroke="#0F4C81" stroke-width="1.5"/>
    <text x="202" y="92" text-anchor="middle" font-family="Segoe UI, Arial" font-size="10" font-weight="700" fill="#0F3559">_prose.py</text>
    <text x="202" y="108" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.2" fill="#374151">NFKC Normalizasyon</text>
    <text x="202" y="121" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.2" fill="#374151">Ofset-Korumalı Maskeleme</text>
    <text x="202" y="134" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.2" fill="#374151">Dengeli Tırnak &amp; Cümle</text>

    <!-- 4 Scanners -->
    <rect x="290" y="12" width="144" height="40" rx="4" fill="#FFFFFF" stroke="#0F4C81" stroke-width="1.2"/>
    <text x="362" y="29" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.2" font-weight="700" fill="#0F4C81">phrase_scan.py</text>
    <text x="362" y="43" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.8" fill="#4B5563">38 kural · çekim · kümeleme</text>

    <rect x="290" y="61" width="144" height="40" rx="4" fill="#FFFFFF" stroke="#0F4C81" stroke-width="1.2"/>
    <text x="362" y="78" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.2" font-weight="700" fill="#0F4C81">structure_scan.py</text>
    <text x="362" y="92" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.8" fill="#4B5563">-mAktAdIr · sentaks · TDK</text>

    <rect x="290" y="110" width="144" height="40" rx="4" fill="#FFFFFF" stroke="#0F4C81" stroke-width="1.2"/>
    <text x="362" y="127" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.2" font-weight="700" fill="#0F4C81">rhythm_scan.py</text>
    <text x="362" y="141" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.8" fill="#4B5563">Burstiness CoV · TTR · -mIş</text>

    <rect x="290" y="159" width="144" height="40" rx="4" fill="#FFFFFF" stroke="#0F4C81" stroke-width="1.2"/>
    <text x="362" y="176" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.2" font-weight="700" fill="#0F4C81">stylometry_scan.py</text>
    <text x="362" y="190" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.8" fill="#4B5563">MATTR-50 · bağlaç · entropi</text>

    <!-- Scoring + Editing -->
    <rect x="462" y="34" width="122" height="62" rx="5" fill="#EFF3F8" stroke="#0F4C81" stroke-width="1.5"/>
    <text x="523" y="56" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.8" font-weight="700" fill="#0F3559">cli.py Puanlama</text>
    <text x="523" y="71" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8" fill="#374151">Tekrar + Uzunluk Ölçeği</text>
    <text x="523" y="84" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8" fill="#374151">0–100 · GECTI / P0</text>

    <rect x="462" y="118" width="122" height="64" rx="5" fill="#F5F4F0" stroke="#4B5563" stroke-width="1.3"/>
    <text x="523" y="140" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.6" font-weight="700" fill="#161B22">Editoryal Onarım</text>
    <text x="523" y="154" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#4B5563">SKILL.md · 6 preset</text>
    <text x="523" y="167" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#4B5563">Sola dallanma · ulaç</text>

    <!-- Preservation & Output -->
    <rect x="610" y="34" width="120" height="80" rx="5" fill="#E6F4EA" stroke="#137333" stroke-width="1.5"/>
    <text x="670" y="54" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.3" font-weight="700" fill="#137333">Korunum Kapısı</text>
    <text x="670" y="69" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#161B22">Tier-0 (9 kontrol)</text>
    <text x="670" y="82" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#161B22">+ [morph] Zeyrek</text>
    <text x="670" y="95" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#161B22">+ [nli] SummaC-ZS</text>
    <text x="670" y="108" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" fill="#161B22">+ FActScore Kontrol</text>

    <rect x="610" y="136" width="120" height="46" rx="5" fill="#0F4C81"/>
    <text x="670" y="156" text-anchor="middle" font-family="Segoe UI, Arial" font-size="9.5" font-weight="700" fill="#FFFFFF">Doğal Türkçe Çıktı</text>
    <text x="670" y="170" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.7" fill="#DCE8F5">Rapor · JSON · CI kodu</text>

    <!-- Connectors -->
    <line x1="118" y1="107" x2="140" y2="107" stroke="#0F4C81" stroke-width="1.4" marker-end="url(#arr)"/>
    <path d="M 262 107 L 274 107 L 274 32 L 288 32" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 262 107 L 274 107 L 274 81 L 288 81" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 262 107 L 274 107 L 274 130 L 288 130" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 262 107 L 274 107 L 274 179 L 288 179" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 434 32 L 448 32 L 448 65 L 460 65" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 434 81 L 448 81 L 448 65 L 460 65" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 434 130 L 448 130 L 448 65 L 460 65" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <path d="M 434 179 L 448 179 L 448 65 L 460 65" fill="none" stroke="#0F4C81" stroke-width="1.2" marker-end="url(#arr)"/>
    <line x1="523" y1="96" x2="523" y2="116" stroke="#0F4C81" stroke-width="1.3" marker-end="url(#arr)"/>
    <path d="M 584 150 L 598 150 L 598 74 L 608 74" fill="none" stroke="#0F4C81" stroke-width="1.3" marker-end="url(#arr)"/>
    <line x1="670" y1="114" x2="670" y2="134" stroke="#0F4C81" stroke-width="1.4" marker-end="url(#arr)"/>
  </svg>
  <div class="caption">Şekil 1 — tr-unslop v0.6.0 uçtan uca deterministik tarama, editoryal onarım ve katmanlı korunum hattı.</div>
</div>

<!-- SAYFA 2: TARAMA MOTORLARI, PUANLAMA VE BAĞLAM MATRİSİ -->
<div class="page-break"></div>

<h2>3. Dört Deterministik Tarayıcı Motoru</h2>
<p>
  Tüm tarayıcılar yalnızca Python standart kütüphanesiyle çalışır; aynı <code>veri/kaliplar.json</code>
  kaynağı hem Python motorunu hem de <code>references/ai-turkcesi-sozlugu.md</code> belgesini besler
  (<code>sozluk_uret.py</code>). Böylece kod ve dokümantasyon birbirinden sapmaz.
</p>

<table>
  <thead>
    <tr>
      <th style="width:20%">Modül</th>
      <th style="width:24%">İncelenen Yapılar</th>
      <th style="width:32%">Öne Çıkan Türkçe Mekanizma</th>
      <th style="width:24%">Ciddiyet ve Eşik</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>phrase_scan.py</code></td>
      <td>38 AI-Türkçesi ve çeviri kalıbı (<code>kaliplar.json</code>)</td>
      <td>Ünlü daralması (<i>oynuyor, zorluyoruz</i>), ünsüz yumuşaması (<i>tutacağını</i>), çoğul/eş fiil biçimleri; <code>DC-DC dönüştürücü</code> muafiyeti</td>
      <td><code>P0/P1/P2/BILGI</code> + <code>kalip_kumelenmesi</code> (<code>P1</code>)</td>
    </tr>
    <tr>
      <td><code>structure_scan.py</code></td>
      <td>Sentaks, bildirme eki, retorik iskelet ve TDK</td>
      <td><code>-mAktAdIr</code> yoğunluğu, ardışık 3+ <code>-mAktAdIr</code>, negatif paralellik, em-dash, <code>, ve</code>, <code>herşey</code>, <code>yada</code>, <code>herhangibir</code></td>
      <td><code>P0/P1/P2</code>; boş satır sonrası konuşma çizgisi muaf</td>
    </tr>
    <tr>
      <td><code>rhythm_scan.py</code></td>
      <td>Cümle uzunluğu varyasyonu (<i>burstiness</i>) ve TTR</td>
      <td>Türkçe kısaltma/ondalık duyarlı cümle bölme, elle satır kaydırma birleştirme, <code>-mIş</code> kanıtsallık sayacı</td>
      <td><code>&ge; 4</code> cümlede <code>CoV &lt; 0.35</code> → <code>P2</code> (akademikte <code>BILGI</code>)</td>
    </tr>
    <tr>
      <td><code>stylometry_scan.py</code></td>
      <td>Klişesiz AI tekdüzeleşmesi (Sourati vd., 2025)</td>
      <td><code>mattr_50</code>, <code>baglac_yogunlugu_100</code>, <code>cumle_basi_cesitliligi</code>, <code>paragraf_uzunluk_cov</code>, cezasız <code>ek_cesitliligi_entropi</code></td>
      <td><b>Asla <code>P0</code> üretmez.</b> Yalnızca <code>P2</code> veya akademik/teknikte <code>BILGI</code></td>
    </tr>
  </tbody>
</table>

<h2>4. Puanlama Matematiği ve Bağlam (Register) Matrisi</h2>
<p>
  Ağırlıklar sabittir: <span class="badge p0">P0 = 14</span> &nbsp; <span class="badge">P1 = 8</span> &nbsp;
  <span class="badge">P2 = 4</span> &nbsp; <span class="badge ok">BILGI = 0</span>. Uzun belgelerde tek
  bir bulgunun haksız ceza üretmesini önlemek ve aynı kalıbın tekrarını yakalamak için iki aşamalı
  normalizasyon uygulanır:
</p>

<div class="formula-box">
  <div class="formula-row">
    <span class="formula-expr">H = &Sigma;<sub>i</sub> w<sub>i</sub> &middot; [1 + 0,5 &middot; (k<sub>i</sub> &minus; 1)]</span>
    <span class="formula-note">Tekrar ağırlıklı ham puan (k<sub>i</sub>: kuralın tekrar adedi)</span>
  </div>
  <div class="formula-row">
    <span class="formula-expr">s(N) = 1,0 &nbsp;(N &le; 100) &nbsp;|&nbsp; (N / 100)<sup>&minus;0,4</sup> &nbsp;(N &gt; 100)</span>
    <span class="formula-note">Uzunluk ölçeği (N: düz yazı sözcük sayısı)</span>
  </div>
  <div class="formula-row">
    <span class="formula-expr">Puan = min(100, round(H &middot; s(N)))</span>
    <span class="formula-note">Normalize 0–100 AI-slop puanı</span>
  </div>
</div>

<table>
  <thead>
    <tr>
      <th>Derece</th>
      <th>Koşul</th>
      <th><code>--kati</code> CI Çıkış Kodu</th>
      <th>Aksiyon</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><span class="badge ok">GECTI</span></td>
      <td><code>slop_puani &le; 20</code> ve <code>P0 == 0</code></td>
      <td class="center"><code>0</code> (korunum geçtiyse)</td>
      <td>Yayınlanabilir / yalnızca atomik iddia kontrolü</td>
    </tr>
    <tr>
      <td><span class="badge">DUZELTME_ONERILIR</span></td>
      <td><code>21 &le; slop_puani &le; 45</code> veya <code>P0 &gt; 0</code></td>
      <td class="center"><code>1</code></td>
      <td>Cerrahi temizleme (<code>temizle</code>) veya onarım</td>
    </tr>
    <tr>
      <td><span class="badge p0">YUKSEK_SLOP</span></td>
      <td><code>slop_puani &gt; 45</code></td>
      <td class="center"><code>1</code></td>
      <td>Tam editoryal yeniden kurulum (<code>onar</code>)</td>
    </tr>
  </tbody>
</table>

<h3>Bağlam (Register) Adaleti</h3>
<table>
  <thead>
    <tr>
      <th>Bağlam</th>
      <th class="center"><code>-mAktAdIr</code></th>
      <th class="center"><code>bu bağlamda</code> / <code>söz konusu</code></th>
      <th class="center"><code>âdeta</code></th>
      <th class="center">Düşük <code>CoV</code></th>
      <th class="center">Düşük <code>MATTR-50</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>blog</code></td><td class="center"><code>P1</code></td><td class="center"><code>P1</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>sosyal-medya</code></td><td class="center"><code>P1</code></td><td class="center"><code>P1</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>teknik</code></td><td class="center"><code>P2</code></td><td class="center"><code>P1</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code></td><td class="center"><code>BILGI</code> (&lt;0,56)</td></tr>
    <tr><td><code>kurumsal</code></td><td class="center"><code>P2</code></td><td class="center"><code>P1</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>akademik</code></td><td class="center"><code>BILGI</code>*</td><td class="center"><code>BILGI</code></td><td class="center"><code>P2</code></td><td class="center"><code>BILGI</code></td><td class="center"><code>BILGI</code> (&lt;0,56)</td></tr>
    <tr><td><code>edebi</code></td><td class="center"><code>P1</code></td><td class="center"><code>P1</code></td><td class="center"><code>BILGI</code></td><td class="center"><code>P2</code></td><td class="center"><code>P2</code> (&lt;0,62)</td></tr>
  </tbody>
</table>
<p style="font-size:7.6pt;color:#4B5563;">* Akademik metinde yalnızca art arda 3+ cümle <code>-mAktAdIr</code> ile biterse <code>maktadir_tekrari (P2)</code> uyarısı verilir. Tekil yumuşak <code>P2</code> sözcükleri (<i>âdeta, derinlemesine, dönüm noktası, dönüştürücü</i>) aynı metinde birikirse <code>kalip_kumelenmesi (P1)</code> yükseltmesi devreye girer.</p>

<!-- SAYFA 3: KATMANLI KORUNUM VE AMPİRİK DEĞERLENDİRME -->
<div class="page-break"></div>

<h2>5. Katmanlı Olgusal Korunum ve Anlam Sadakati</h2>
<p>
  Metni doğallaştırırken sayı, birim, kod, özel ad veya olumsuzluk kutbu bozulursa sonuç
  başarısız sayılır. <code>tr-unslop</code> bu riski üç katmanlı bir güvenlik ağıyla yönetir:
</p>

<div class="two-col">
  <div class="card">
    <h3>Katman 0 — Deterministik (<code>validate_preservation.py</code>)</h3>
    <ul>
      <li><b>Sayı, ölçek ve birim:</b> <code>14 dakika → 14 saat</code>, <code>5 milyon → 5 milyar</code>, yazıyla sayılar (<i>üç → beş</i>), <code>%20 ↔ yüzde 20</code> eşdeğerliği.</li>
      <li><b>Bağlam takası:</b> <code>A %20, B %35 → A %35, B %20</code> yakalanır.</li>
      <li><b>Kod ve URL:</b> <code>```</code>/<code>~~~</code> blokları ve satır içi kod birebir; URL'ler sondaki noktalama temizlenerek korunur.</li>
      <li><b>Zaman ve özel ad:</b> Ay/gün adları (<code>ocak → mart</code>) ve çok sözcüklü/kesmeli/kısaltmalı özel adlar (<code>AWS → GCP</code>). Cümle başına taşınan adlar (<i>Redis</i>) yanlış alarm vermez.</li>
      <li><b>Kutup ve kiplik:</b> Tablo ve <code>&gt;</code> blokları dahil olumsuz ekler (<code>-memeli, -mezse, -mese, -meyip, -madan, -madığı, -mayan</code>), özne-fiil takası, <code>-lI ↔ -sIz</code> ve cümle-sonu olumsuz emir. Sözlükselleşmiş sıfatlar (<i>ölçeklenebilir, sürdürülebilir</i>) ihtiyat sayılmaz.</li>
    </ul>
  </div>
  <div class="card">
    <h3>Katman 1 — İsteğe Bağlı Eklentiler</h3>
    <ul>
      <li><b><code>tr-unslop[morph]</code> (<code>--bicimbilim</code>):</b> <code>ZeyrekCozumleyici</code> ile olumsuz emir <code>-mA</code> (<code>Neg+Imp</code>) ve ad-fiil <code>-mA</code> (<code>Inf2/Noun</code>) ayrımı bağlamsal biçimbilimle güçlendirilir. Çekirdek varsayılan olarak sıfır bağımlılıklı <code>KuralTabanliCozumleyici</code> kullanır.</li>
      <li><b><code>tr-unslop[nli]</code> (<code>--nli</code>):</b> SummaC-ZS (Laban vd., 2022) yaklaşımıyla her yeni cümleyi kaynak cümlelere karşı <code>mDeBERTa-v3-base-mnli-xnli</code> ile puanlar; çelişki (<code>&ge; 0,70</code>) ve desteksiz ekleme (<code>&lt; 0,35</code>) uyarısı verir.</li>
    </ul>
    <h3>Katman 2 — FActScore Atomik İddia</h3>
    <p style="font-size:8.2pt;margin-bottom:0;">
      <code>SKILL.md</code> ve <code>references/olgusal-sadakat.md</code>, her yeniden yazım sonunda
      atomik iddiaların kaynak cümleyle eşlenmesini (<code>DESTEKLENIYOR</code> / <code>CELISIYOR</code> /
      <code>DESTEKSIZ</code>) ve silme testini zorunlu kılar.
    </p>
  </div>
</div>

<div class="callout warn">
  <b>Şeffaflık Uyarısı:</b> Deterministik <code>korunum.durum == "GECTI"</code> sonucu anlamın %100
  korunduğunu garanti etmez. Regex ve biçimbilim tabanlı denetimler örtük anlamsal çelişkileri
  kaçırabilir; kritik metinlerde <code>--nli</code> ve Katman-2 atomik iddia doğrulaması birlikte
  uygulanmalıdır.
</div>

<h2>6. Ampirik Değerlendirme: Sentetik Regresyon ve 2022 Öncesi Kör Derlem</h2>
<p>
  Önceki sürümlerdeki yalnızca sentetik testlerden doğan aşırı iyimserliği (<code>F1 = 1,000</code>)
  gidermek için <code>evals/kor_derlem_olustur.py</code> ile ChatGPT öncesi gerçek Türkçe insan
  metinleri toplanmıştır: <b>22 Türkçe Vikipedi paragrafı</b> (<code>rvstart=2022-10-31T23:59:59Z</code>,
  CC BY-SA 4.0) ve <b>12 OpenAlex Türkçe akademik özeti</b> (2015–2021). Karşısına 24 açık ve
  nötr üsluplu AI paragrafı (<code>notr_istem_ai_ornegi</code>) eklenmiştir.
</p>

<table>
  <thead>
    <tr>
      <th>Değerlendirme Seti</th>
      <th class="center">Kayıt</th>
      <th class="center">TP / FP / TN / FN</th>
      <th class="center">İnsan FPR</th>
      <th class="center">Precision</th>
      <th class="center">Recall</th>
      <th class="center">F1</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>evals/derlem.json</code> (Sentetik Regresyon)</td>
      <td class="center">40</td>
      <td class="center">21 / 0 / 19 / 0</td>
      <td class="center">0,000</td>
      <td class="center">1,000</td>
      <td class="center">1,000</td>
      <td class="center">1,000</td>
    </tr>
    <tr>
      <td><b><code>evals/kor_derlem.json</code> (2022 Öncesi Kör)</b></td>
      <td class="center"><b>58</b></td>
      <td class="center"><b>9 / 1 / 33 / 15</b></td>
      <td class="center"><b>0,029</b></td>
      <td class="center"><b>0,900</b></td>
      <td class="center"><b>0,375</b></td>
      <td class="center"><b>0,529</b></td>
    </tr>
  </tbody>
</table>

<h3>Kör Derlem Metrik Görselleştirmesi</h3>
<table style="border:none;">
  <tr style="background:none;">
    <td style="border:none;width:24%;padding:4px 6px;"><b>Kesinlik (Precision)</b></td>
    <td style="border:none;width:64%;padding:4px 6px;"><div class="bar-track"><div class="bar-fill" style="width:90%"></div></div></td>
    <td style="border:none;width:12%;padding:4px 6px;text-align:right;"><b>0,900</b></td>
  </tr>
  <tr style="background:none;">
    <td style="border:none;padding:4px 6px;"><b>Doğru Negatif (1−FPR)</b></td>
    <td style="border:none;padding:4px 6px;"><div class="bar-track"><div class="bar-fill" style="width:97.1%"></div></div></td>
    <td style="border:none;padding:4px 6px;text-align:right;"><b>0,971</b></td>
  </tr>
  <tr style="background:none;">
    <td style="border:none;padding:4px 6px;"><b>Duyarlılık (Recall)</b></td>
    <td style="border:none;padding:4px 6px;"><div class="bar-track"><div class="bar-fill muted" style="width:37.5%"></div></div></td>
    <td style="border:none;padding:4px 6px;text-align:right;"><b>0,375</b></td>
  </tr>
  <tr style="background:none;">
    <td style="border:none;padding:4px 6px;"><b>F1 (Kör Taban)</b></td>
    <td style="border:none;padding:4px 6px;"><div class="bar-track"><div class="bar-fill" style="width:52.9%"></div></div></td>
    <td style="border:none;padding:4px 6px;text-align:right;"><b>0,529</b></td>
  </tr>
</table>

<p>
  <b>Log-Odds Aşırı Sözcük Bulguları (Kobak vd., 2025):</b> Gerçek 2022 öncesi insan metinlerinde
  yalnızca <code>oa_04</code> akademik özeti (<i>"sadece niceliğin değil, aynı zamanda"</i>) tekil
  yanlış alarm üretmiştir. Buna karşılık <code>derinlemesine</code> sözcüğünün 3 ayrı 2015–2021
  özetinde geçmesi, v0.5.0'daki <code>P0 → P2</code> kalibrasyonunu ampirik olarak doğrulamıştır.
  En yüksek aşırı frekanslı (<i>excess</i>) 2-gram adayları: <code>aynı zamanda</code> (z=+3,61),
  <code>bununla birlikte</code> (z=+2,98), <code>sonuç olarak</code> (z=+2,62) ve <code>kritik bir</code> (z=+2,62).
</p>

<!-- SAYFA 4: API HIZLI KARTI, LAMP-TR VE KAYNAKÇA -->
<div class="page-break"></div>

<h2>7. Python API ve CLI Hızlı Kartı</h2>
<p>Ayrıntılı dönüş şemaları, özel protokoller ve hata türleri için <code>docs/API-REFERANSI.md</code> dosyasına bakınız.</p>

<pre>from tr_unslop import analiz_et, korunum_dogrula, stilometri_tara

# 1. Tam analiz (kalıp + yapı/TDK + ritim + stilometri)
rapor = analiz_et("Günümüzün hızla değişen dünyasında kritik bir rol oynuyor.", baglam="blog")
print(rapor["slop_puani"], rapor["derece"], rapor["metrikler"]["mattr_50"])

# 2. Olgusal korunum kontrolü (+ isteğe bağlı biçimbilim ve NLI)
kor = korunum_dogrula(
    orijinal="Parolayı değiştirme. Yanıt süresi 14 dakika.",
    duzenlenmis="Parolayı değiştir. Yanıt süresi 14 saat.",
    bicimbilim=False,   # True -> ZeyrekCozumleyici ([morph])
    nli=False,          # True -> SummaC-ZS mDeBERTa ([nli])
)
print(kor["durum"], kor["uyarilar"])</pre>

<table>
  <thead>
    <tr>
      <th style="width:43%">CLI Komutu</th>
      <th style="width:57%">Amaç</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>tr-unslop --dosya girdi.txt --baglam blog</code></td><td>Tek dosyayı bağlama göre Markdown raporla analiz eder</td></tr>
    <tr><td><code>tr-unslop --dosya a.txt --format json</code></td><td>Otomasyon ve CI için yapısal JSON çıktısı üretir</td></tr>
    <tr><td><code>tr-unslop --kati yazi1.md yazi2.md</code></td><td>Çoklu dosya / <code>pre-commit</code> kapısı (hata varsa çıkış kodu <code>1</code>)</td></tr>
    <tr><td><code>tr-unslop --dosya yeni.txt --karsilastir eski.txt --kati</code></td><td>Slop eşiği ve Tier-0 korunum kontrolünü birlikte koşar</td></tr>
    <tr><td><code>... --bicimbilim --nli --nli-model &lt;ad&gt;</code></td><td>İsteğe bağlı Zeyrek biçimbilim ve SummaC-ZS NLI katmanlarını açar</td></tr>
  </tbody>
</table>

<h3>LAMP-TR Önce/Sonra Değerlendirme Özeti (Chakrabarty vd., CHI 2025)</h3>
<table>
  <thead>
    <tr>
      <th>ID</th>
      <th>Bağlam</th>
      <th class="center">Önce → Sonra</th>
      <th class="center">Δ Puan</th>
      <th class="center">MATTR-50</th>
      <th class="center">Korunum</th>
      <th class="center">İnsan Kör Puanı</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>lamp_01</code></td><td><code>blog</code></td><td class="center">100 → 0</td><td class="center">−100</td><td class="center">0,940 → 1,000</td><td class="center"><span class="badge ok">GECTI</span></td><td class="center">bekliyor</td></tr>
    <tr><td><code>lamp_02</code></td><td><code>teknik</code></td><td class="center">36 → 0</td><td class="center">−36</td><td class="center">1,000 → 1,000</td><td class="center"><span class="badge ok">GECTI</span></td><td class="center">bekliyor</td></tr>
    <tr><td><code>lamp_03</code></td><td><code>kurumsal</code></td><td class="center">40 → 0</td><td class="center">−40</td><td class="center">0,971 → 1,000</td><td class="center"><span class="badge ok">GECTI</span></td><td class="center">bekliyor</td></tr>
    <tr><td><code>lamp_04</code></td><td><code>sosyal-medya</code></td><td class="center">42 → 0</td><td class="center">−42</td><td class="center">0,970 → 1,000</td><td class="center"><span class="badge ok">GECTI</span></td><td class="center">bekliyor</td></tr>
  </tbody>
</table>

<h2>8. Seçilmiş Bilimsel Kaynakça</h2>
<ol class="ref-list">
  <li>Kobak, D., González-Márquez, R., Horvát, E.-Á., &amp; Lause, J. (2025). <i>Delving into LLM-assisted writing in biomedical publications through excess vocabulary.</i> Science Advances, 11(27). DOI: 10.1126/sciadv.adt3813 · arXiv:2406.07016.</li>
  <li>Liang, W., Yuksekgonul, M., Mao, Y., Wu, E., &amp; Zou, J. (2023). <i>GPT detectors are biased against non-native English writers.</i> Patterns. arXiv:2304.02819.</li>
  <li>Liang, W. vd. (2024). <i>Mapping the Increasing Use of LLMs in Scientific Papers.</i> arXiv:2404.01268.</li>
  <li>Chakrabarty, T., Laban, P., Agarwal, D., Muresan, S., &amp; Wu, C.-S. (2024). <i>Art or Artifice? Large Language Models and the False Promise of Creativity.</i> CHI 2024. arXiv:2309.14556.</li>
  <li>Chakrabarty, T. vd. (2025). <i>Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits.</i> CHI 2025. arXiv:2409.14509.</li>
  <li>Sourati, Z., Ziabari, A. S., &amp; Dehghani, M. (2025). <i>The Homogenizing Effect of Large Language Models on Human Expression and Thought.</i> arXiv:2508.01491.</li>
  <li>Mitchell, E., Lee, Y., Khazatsky, A., Manning, C. D., &amp; Finn, C. (2023). <i>DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature.</i> arXiv:2301.11305.</li>
  <li>Bao, G., Zhao, Y., Teng, Z., Yang, L., &amp; Zhang, Y. (2024). <i>Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature.</i> arXiv:2310.05130.</li>
  <li>Hans, A. vd. (2024). <i>Spotting LLMs With Binoculars: Zero-Shot Detection of Machine-Generated Text.</i> arXiv:2401.12070.</li>
  <li>Macko, D. vd. (2023). <i>MULTITuDE: Large-Scale Multilingual Machine-Generated Text Detection Benchmark.</i> arXiv:2310.13606.</li>
  <li>Wang, Y. vd. (2024). <i>M4GT-Bench: Evaluation Benchmark for Black-Box Machine-Generated Text Detection.</i> arXiv:2402.11175.</li>
  <li>Ozdemir, O. (2026). <i>From Perceptions To Evidence: Detecting AI-Generated Content In Turkish News Media With A Fine-Tuned Bert Classifier.</i> arXiv:2602.13504.</li>
  <li>Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W., Koh, P. W., Iyyer, M., Zettlemoyer, L., &amp; Hajishirzi, H. (2023). <i>FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation.</i> EMNLP 2023. arXiv:2305.14251.</li>
  <li>Zha, Y., Yang, Y., Li, R., &amp; Hu, Z. (2023). <i>AlignScore: Evaluating Factual Consistency with a Unified Alignment Function.</i> ACL 2023. arXiv:2305.16739.</li>
  <li>Laban, P., Schnabel, T., Bennett, P. N., &amp; Hearst, M. A. (2022). <i>SummaC: Re-Visiting NLI-based Models for Inconsistency Detection in Summarization.</i> TACL. arXiv:2111.09525.</li>
  <li>Çöltekin, Ç. (2010). <i>A Freely Available Morphological Analyzer for Turkish (TRmorph).</i> LREC 2010.</li>
  <li>Türk, U. vd. (2022). <i>Resources for Turkish Dependency Parsing: Introducing the BOUN Treebank and the BoAT Annotation Tool.</i> Language Resources and Evaluation, 56(1), 259–307.</li>
</ol>

<div class="callout" style="margin-top:12px;">
  <b>Atıf ve Yeniden Üretim:</b> BibTeX kayıtları <code>docs/referanslar.bib</code> ve yazılım atıf bilgisi
  <code>CITATION.cff</code> dosyasında yer alır. Bu PDF <code>python docs/teknik_rapor_uret.py</code> komutuyla
  sıfır harici Python bağımlılığı kullanılarak yeniden üretilebilir.
</div>

</body>
</html>
"""


def _tarayici_bul() -> str | None:
    for aday in TARAYICI_ADAYLARI:
        p = pathlib.Path(aday)
        if p.exists():
            return str(p)
        bulunan = shutil.which(aday)
        if bulunan:
            return bulunan
    return None


def main() -> int:
    tarayici = _tarayici_bul()
    if not tarayici:
        print("HATA: Edge veya Chrome bulunamadı. PDF üretilemiyor.", file=sys.stderr)
        return 1

    CIKTI_PDF.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_yolu = pathlib.Path(tmp) / "tr_unslop_rapor.html"
        html_yolu.write_text(HTML_SABLON, encoding="utf-8")
        cmd = [
            tarayici,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={CIKTI_PDF}",
            html_yolu.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not CIKTI_PDF.exists():
            print(f"HATA: PDF derlenemedi (kod={proc.returncode}): {proc.stderr}", file=sys.stderr)
            return 1

    boyut = CIKTI_PDF.stat().st_size
    print(f"Üretildi: {CIKTI_PDF} ({boyut:,} bayt)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
