#!/usr/bin/env python3
"""tr-unslop teknik notu PDF üreticisi (klasik LaTeX article / booktabs düzeni).

Sıfır harici Python bağımlılığıyla çalışır. Monokrom A4 HTML/CSS ve ince
çizgili vektörel SVG şemasını geçici dosyaya yazıp yerel Edge veya Chrome
headless üzerinden `docs/tr-unslop-teknik-rapor.pdf` olarak basar.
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
<title>tr-unslop 0.6.0 Teknik Notu</title>
<style>
  @page {
    size: A4;
    margin: 18mm 22mm 19mm 22mm;
    @bottom-center {
      content: counter(page);
      font-family: Georgia, Cambria, "Times New Roman", serif;
      font-size: 9pt;
      color: #444444;
    }
  }
  @page :first {
    @bottom-center { content: ""; }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: Georgia, Cambria, "Times New Roman", serif;
    font-size: 9.2pt;
    line-height: 1.42;
    color: #111111;
    background: #FFFFFF;
  }
  header.doc-head {
    border-bottom: 0.6pt solid #111111;
    padding-bottom: 10pt;
    margin-bottom: 14pt;
  }
  h1.doc-title {
    font-size: 18pt;
    font-weight: 400;
    line-height: 1.2;
    margin: 0 0 6pt 0;
    color: #111111;
    letter-spacing: -0.01em;
  }
  .doc-meta {
    font-size: 9pt;
    color: #444444;
    line-height: 1.4;
  }
  .abstract {
    margin: 0 18pt 16pt 18pt;
    font-size: 9pt;
    line-height: 1.44;
    color: #222222;
  }
  .abstract-label {
    font-weight: 700;
    font-variant: small-caps;
    letter-spacing: 0.04em;
    margin-right: 4pt;
  }
  h2 {
    font-size: 11.6pt;
    font-weight: 700;
    margin: 18pt 0 6pt 0;
    color: #111111;
    break-after: avoid;
  }
  h2 .sec-no {
    display: inline-block;
    width: 18pt;
    font-weight: 400;
  }
  p {
    margin: 0 0 7.5pt 0;
    text-align: justify;
    hyphens: auto;
  }
  p.noindent { text-indent: 0; }
  code {
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.4pt;
    color: #111111;
  }
  pre {
    font-family: Consolas, "Courier New", monospace;
    font-size: 8pt;
    line-height: 1.42;
    margin: 8pt 0 11pt 0;
    padding: 7pt 0 7pt 10pt;
    border-left: 0.8pt solid #999999;
    background: #FFFFFF;
    color: #111111;
    break-inside: avoid;
    overflow-x: auto;
  }
  table.booktabs {
    width: 100%;
    border-collapse: collapse;
    margin: 9pt 0 12pt 0;
    font-size: 8.6pt;
    line-height: 1.38;
    break-inside: avoid;
  }
  table.booktabs caption {
    caption-side: top;
    text-align: left;
    font-size: 8.6pt;
    margin-bottom: 4pt;
    color: #222222;
  }
  table.booktabs thead tr {
    border-top: 1.1pt solid #111111;
    border-bottom: 0.5pt solid #111111;
  }
  table.booktabs tbody tr:last-child {
    border-bottom: 1.1pt solid #111111;
  }
  table.booktabs th {
    font-weight: 700;
    text-align: left;
    padding: 4.5pt 5pt;
    vertical-align: bottom;
  }
  table.booktabs td {
    padding: 4pt 5pt;
    vertical-align: top;
    text-align: left;
  }
  table.booktabs th.num,
  table.booktabs td.num {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  table.booktabs th.ctr,
  table.booktabs td.ctr {
    text-align: center;
  }
  .tbl-note {
    font-size: 7.9pt;
    color: #444444;
    margin: -7pt 0 11pt 0;
    line-height: 1.35;
  }
  .eq-block {
    margin: 7pt 0 10pt 0;
    break-inside: avoid;
  }
  .eq-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    padding: 2.5pt 0 2.5pt 18pt;
    font-size: 9.6pt;
  }
  .eq-num {
    font-size: 8.8pt;
    color: #333333;
  }
  figure {
    margin: 12pt 0 13pt 0;
    padding: 0;
    break-inside: avoid;
  }
  figcaption {
    font-size: 8.4pt;
    line-height: 1.36;
    color: #333333;
    margin-top: 5pt;
  }
  ol.refs {
    margin: 4pt 0 6pt 0;
    padding-left: 18pt;
    font-size: 7.8pt;
    line-height: 1.34;
    color: #111111;
  }
  ol.refs li {
    margin-bottom: 2.3pt;
    padding-left: 2pt;
    text-align: left;
  }
  .foot-line {
    border-top: 0.5pt solid #888888;
    margin-top: 12pt;
    padding-top: 6pt;
    font-size: 8pt;
    color: #444444;
  }
</style>
</head>
<body>

<header class="doc-head">
  <h1 class="doc-title">tr-unslop: Türkçe metinlerde yapay üslup izlerini tarama ve anlam korunumu</h1>
  <div class="doc-meta">
    Mustafa Can Nacak &nbsp;·&nbsp; Sürüm 0.6.0 &nbsp;·&nbsp; 31 Aralık 2026 &nbsp;·&nbsp; MIT Lisansı<br>
    Kaynak kod: <code>https://github.com/mustafacannacak-ux/tr-unslop</code>
  </div>
</header>

<div class="abstract">
  <span class="abstract-label">Özet.</span>
  Bu not, Türkçe metinlerdeki yapay zekâ kalıplarını, çeviri kokan cümle iskeletlerini ve TDK
  yazım hatalarını tespit eden sıfır bağımlılıklı <code>tr-unslop</code> paketinin tasarımını ve
  ölçüm sonuçlarını özetler. Tarama katmanı metni değiştirmez; yalnızca kural eşleşmesi, konum ve
  stilometrik metrik üretir. Editoryal düzeltme ayrı tutulur ve çıktının sayı, kod, özel ad,
  olumsuzluk ile ihtiyat açısından orijinale sadık kalıp kalmadığı katmanlı bir denetimle
  sınanır. 2022 öncesi toplanmış 34 gerçek Türkçe insan metninde (22 Vikipedi paragrafı, 12
  OpenAlex akademik özeti) yanlış alarm oranı 1/34 (0,029) olarak ölçülmüştür. Aynı çekirdek,
  kısa ve klişesiz 24 yapay metinden yalnızca 11'ini (duyarlılık 0,458) yakalar. Bu ayrım raporda
  açıkça bırakılmıştır.
</div>

<h2><span class="sec-no">1</span>Neden ayrı bir tarayıcı?</h2>
<p>
  Dil modellerinin ürettiği Türkçe taslakları okurken sorun çoğu zaman tekil yazım hatası değil,
  cümle kurgusunda biriken tekdüzeliktir. İngilizce ağırlıklı eğitim verisi yüzünden yan cümleler
  sağa doğru uzar, fiillerin yerini kalıp isim tamlamaları alır ve paragraflar birbirine benzeyen
  uzunluklarda akar. Böyle bir metni başka bir dil modeline doğrudan yeniden yazdırmak ilk bakışta
  işe yarar görünür. Ne var ki model çoğu zaman ya bir klişeyi başka bir klişeyle değiştirir ya da
  kaynakta olmayan bir ayrıntı ekler.
</p>
<p>
  Ters tarafta salt olasılık (perplexity) temelli dedektörlerin bilinen bir yanlılığı vardır.
  Liang vd. (2023), sade ve öngörülebilir söz varlığıyla yazan insan metinlerinin bu tür araçlarda
  sıkça yanlışlıkla yapay sayıldığını göstermiştir. <code>tr-unslop</code> bu iki uç arasında dar
  bir rol üstlenir. Çekirdek paket yalnızca Python standart kütüphanesiyle çalışır, metni
  kendisi değiştirmez ve kesin konuşabileceği yapısal sinyalleri raporlar. Akademik bir metinde
  <code>-mAktAdIr</code> eki doğal durduğu için ceza almaz. Blog yazısında aynı ek uyarı üretir.
  Tek kelimeye yaslanıp temiz bir insan yazısını düşürmek istemeyiz.
</p>

<h2><span class="sec-no">2</span>Mimari ve metin maskeleme</h2>
<p>
  Girdi önce <code>tr_unslop/_prose.py</code> modülünden geçer. Burada yapılan işlem basit bir
  temizleme değildir: kod blokları (üçlü ters tırnak ve <code>~~~</code>), satır içi kod,
  bağlantılar, başlıklar, Markdown tabloları ve <code>&gt;</code> alıntı blokları satır sonları
  korunarak boşlukla maskelenir. Satır sonlarını silmediğimiz için sonraki tarayıcıların bulduğu
  karakter indeksleri doğrudan orijinal dosyadaki 1-tabanlı satır ve sütuna karşılık gelir.
</p>
<p>
  Doğrudan alıntılar dengeli tırnak çiftleriyle taranır ve yalnızca dört sözcük veya daha uzun
  alıntılar maskelenir. İlk sürümlerde bu sınır yoktu; bir cümlede <code>"AI"</code> ve
  <code>"YZ"</code> gibi iki kısa terim geçtiğinde aradaki tüm düz yazı alıntı sanılıp
  atlanıyordu. Unicode NFKC normalizasyonu stilize fontları açar, sözcük regex'i şapkalı Türkçe
  harfleri (<code>â</code>, <code>î</code>, <code>û</code>) bölmez ve tek satır sonuyla elle
  kaydırılmış paragraflar cümle bölme öncesinde birleştirilir. Şekil 1 bu akışı gösterir.
</p>

<figure>
  <svg viewBox="0 0 640 164" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="tr-unslop monokrom mimari diyagramı">
    <defs>
      <marker id="marr" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="5.5" markerHeight="5.5" orient="auto">
        <path d="M 0 1 L 7.5 4 L 0 7 z" fill="#111111"/>
      </marker>
    </defs>
    <!-- Input -->
    <rect x="6" y="56" width="82" height="52" fill="#FFFFFF" stroke="#111111" stroke-width="0.9"/>
    <text x="47" y="79" text-anchor="middle" font-family="Georgia, serif" font-size="9" fill="#111111">Girdi metin</text>
    <text x="47" y="93" text-anchor="middle" font-family="Consolas, monospace" font-size="7.2" fill="#444444">dosya / stdin</text>

    <!-- Masking -->
    <rect x="108" y="48" width="96" height="68" fill="#FFFFFF" stroke="#111111" stroke-width="0.9"/>
    <text x="156" y="72" text-anchor="middle" font-family="Consolas, monospace" font-size="8.2" fill="#111111">_prose.py</text>
    <text x="156" y="87" text-anchor="middle" font-family="Georgia, serif" font-size="7.8" fill="#333333">NFKC ve maskeleme</text>
    <text x="156" y="100" text-anchor="middle" font-family="Georgia, serif" font-size="7.8" fill="#333333">dengeli tırnak</text>

    <!-- 4 scanners -->
    <rect x="228" y="10" width="124" height="30" fill="#FFFFFF" stroke="#111111" stroke-width="0.8"/>
    <text x="290" y="29" text-anchor="middle" font-family="Consolas, monospace" font-size="7.8" fill="#111111">phrase_scan.py</text>

    <rect x="228" y="48" width="124" height="30" fill="#FFFFFF" stroke="#111111" stroke-width="0.8"/>
    <text x="290" y="67" text-anchor="middle" font-family="Consolas, monospace" font-size="7.8" fill="#111111">structure_scan.py</text>

    <rect x="228" y="86" width="124" height="30" fill="#FFFFFF" stroke="#111111" stroke-width="0.8"/>
    <text x="290" y="105" text-anchor="middle" font-family="Consolas, monospace" font-size="7.8" fill="#111111">rhythm_scan.py</text>

    <rect x="228" y="124" width="124" height="30" fill="#FFFFFF" stroke="#111111" stroke-width="0.8"/>
    <text x="290" y="143" text-anchor="middle" font-family="Consolas, monospace" font-size="7.8" fill="#111111">stylometry_scan.py</text>

    <!-- Scoring + Edit -->
    <rect x="376" y="26" width="110" height="48" fill="#FFFFFF" stroke="#111111" stroke-width="0.9"/>
    <text x="431" y="47" text-anchor="middle" font-family="Consolas, monospace" font-size="8" fill="#111111">cli.py</text>
    <text x="431" y="61" text-anchor="middle" font-family="Georgia, serif" font-size="7.8" fill="#333333">puanlama (0-100)</text>

    <rect x="376" y="92" width="110" height="48" fill="#FFFFFF" stroke="#111111" stroke-width="0.9" stroke-dasharray="3,2"/>
    <text x="431" y="113" text-anchor="middle" font-family="Georgia, serif" font-size="8.4" fill="#111111">Editoryal onarım</text>
    <text x="431" y="127" text-anchor="middle" font-family="Consolas, monospace" font-size="7.1" fill="#444444">SKILL.md / presets</text>

    <!-- Preservation -->
    <rect x="510" y="36" width="124" height="92" fill="#FFFFFF" stroke="#111111" stroke-width="0.9"/>
    <text x="572" y="56" text-anchor="middle" font-family="Georgia, serif" font-size="8.6" font-weight="700" fill="#111111">Korunum denetimi</text>
    <line x1="522" y1="62" x2="622" y2="62" stroke="#999999" stroke-width="0.5"/>
    <text x="572" y="76" text-anchor="middle" font-family="Georgia, serif" font-size="7.6" fill="#333333">Tier-0 (regex / kod)</text>
    <text x="572" y="89" text-anchor="middle" font-family="Georgia, serif" font-size="7.6" fill="#333333">Zeyrek [morph]</text>
    <text x="572" y="102" text-anchor="middle" font-family="Georgia, serif" font-size="7.6" fill="#333333">SummaC-ZS [nli]</text>
    <text x="572" y="115" text-anchor="middle" font-family="Georgia, serif" font-size="7.6" fill="#333333">Atomik iddia kontrolü</text>

    <!-- Arrows -->
    <line x1="88" y1="82" x2="107" y2="82" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 204 82 L 216 82 L 216 25 L 227 25" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 204 82 L 216 82 L 216 63 L 227 63" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 204 82 L 216 82 L 216 101 L 227 101" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 204 82 L 216 82 L 216 139 L 227 139" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 352 25 L 364 25 L 364 50 L 375 50" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 352 63 L 364 63 L 364 50 L 375 50" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 352 101 L 364 101 L 364 50 L 375 50" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 352 139 L 364 139 L 364 50 L 375 50" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <line x1="431" y1="74" x2="431" y2="91" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
    <path d="M 486 116 L 498 116 L 498 82 L 509 82" fill="none" stroke="#111111" stroke-width="0.8" marker-end="url(#marr)"/>
  </svg>
  <figcaption>Şekil 1. <code>tr-unslop</code> işlem hattı. Kesik çizgili kutu model veya insan editör tarafından yürütülen yeniden yazım adımıdır; diğer tüm kutular deterministik Python modülleridir.</figcaption>
</figure>

<h2><span class="sec-no">3</span>Tarayıcılar, bağlamlar ve puanlama</h2>
<p>
  Kalıp tanımları <code>tr_unslop/veri/kaliplar.json</code> dosyasında tek kaynak olarak tutulur;
  <code>sozluk_uret.py</code> bu dosyadan Markdown sözlüğü üretir. Böylece kod ve doküman birbirinden
  kopmaz. Çekimler Türkçe ses olaylarını hesaba katar: örneğin <code>-yor</code> ekinden önceki
  ünlü daralması (<i>oynuyor</i>, <i>zorluyoruz</i>) ve ünsüz yumuşaması (<i>tutacağını</i>)
  desenlere dahildir. <i>Derinlemesine savunma</i> ya da <i>DC-DC dönüştürücü</i> gibi teknik
  terimler ise muaf bırakılır. Tablo 1 dört tarayıcıyı özetler.
</p>

<table class="booktabs">
  <caption>Tablo 1. Çekirdek tarayıcı modülleri ve ürettikleri başlıca sinyaller.</caption>
  <thead>
    <tr>
      <th style="width:24%">Modül</th>
      <th style="width:49%">Ne arar?</th>
      <th style="width:27%">Üretilen seviyeler</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>phrase_scan.py</code></td>
      <td>38 kalıp (<code>kaliplar.json</code>), çekim varyantları ve yumuşak sözcük birikmesi (<code>kalip_kumelenmesi</code>)</td>
      <td><code>P0</code>, <code>P1</code>, <code>P2</code>, <code>BILGI</code></td>
    </tr>
    <tr>
      <td><code>structure_scan.py</code></td>
      <td><code>-mAktAdIr</code> yoğunluğu ve ardışık üçlü tekrar, negatif paralellik iskeleti, TDK yazım ve noktalama hataları</td>
      <td><code>P0</code>, <code>P1</code>, <code>P2</code>, <code>BILGI</code></td>
    </tr>
    <tr>
      <td><code>rhythm_scan.py</code></td>
      <td>Cümle uzunluğu değişim katsayısı (CoV &lt; 0,35, en az 4 cümle), TTR ve <code>-mIş</code> kanıtsallık sayacı</td>
      <td><code>P2</code> veya akademikte <code>BILGI</code></td>
    </tr>
    <tr>
      <td><code>stylometry_scan.py</code></td>
      <td><code>mattr_50</code>, 100 sözcükte bağlaç yoğunluğu, cümle başı çeşitliliği, paragraf uzunluk CoV ve cezasız ek entropisi</td>
      <td>Yalnızca <code>P2</code> veya <code>BILGI</code> (asla <code>P0</code> değil)</td>
    </tr>
  </tbody>
</table>

<p>
  Puanlama üç pozitif ciddiyet ağırlığı kullanır: <code>P0 = 14</code>, <code>P1 = 8</code>,
  <code>P2 = 4</code> (<code>BILGI = 0</code>). Aynı kural bir metinde <i>k<sub>i</sub></i> kez
  geçtiğinde sonraki tekrarlar yarım ağırlıkla eklenir. Yüz sözcükten uzun metinlerde tek bir
  uyarının haksız ağırlık kazanmasını önlemek için puan uzunluk ölçeğiyle çarpılır:
</p>

<div class="eq-block">
  <div class="eq-row">
    <span><i>H</i> = &Sigma;<sub><i>i</i></sub> <i>w<sub>i</sub></i> &middot; [1 + 0,5 (<i>k<sub>i</sub></i> &minus; 1)]</span>
    <span class="eq-num">(1)</span>
  </div>
  <div class="eq-row">
    <span><i>s</i>(<i>N</i>) = 1 &nbsp; (<i>N</i> &le; 100), &nbsp;&nbsp; (<i>N</i> / 100)<sup>&minus;0,4</sup> &nbsp; (<i>N</i> &gt; 100)</span>
    <span class="eq-num">(2)</span>
  </div>
  <div class="eq-row">
    <span>Puan = min(100, round(<i>H</i> &middot; <i>s</i>(<i>N</i>)))</span>
    <span class="eq-num">(3)</span>
  </div>
</div>

<p>
  Puan 20 ve altındaysa ve hiç <code>P0</code> bulgusu yoksa metin <code>GECTI</code> alır. Puan
  21 ile 45 arasındaysa ya da en az bir <code>P0</code> varsa <code>DUZELTME_ONERILIR</code>,
  45'in üzerindeyse <code>YUKSEK_SLOP</code> döner. <i>âdeta</i>, <i>derinlemesine</i>,
  <i>dönüm noktası</i> ve <i>dönüştürücü</i> gibi tekil sözcükler <code>P2</code> seviyesinde
  tutulur; ancak aynı metinde birden çok yumuşak kalıp birikirse <code>kalip_kumelenmesi</code>
  (<code>P1</code>) devreye girer. Bağlam bazlı farklar Tablo 2'dedir.
</p>

<table class="booktabs">
  <caption>Tablo 2. Altı yazım bağlamında seçili kuralların ciddiyet düzeyi.</caption>
  <thead>
    <tr>
      <th>Bağlam</th>
      <th class="ctr"><code>-mAktAdIr</code></th>
      <th class="ctr"><code>bu bağlamda</code></th>
      <th class="ctr"><code>âdeta</code></th>
      <th class="ctr">Düşük CoV</th>
      <th class="ctr">Düşük MATTR-50</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>blog</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>sosyal-medya</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>teknik</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>BILGI</code> (&lt;0,56)</td></tr>
    <tr><td><code>kurumsal</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code> (&lt;0,62)</td></tr>
    <tr><td><code>akademik</code></td><td class="ctr"><code>BILGI</code>*</td><td class="ctr"><code>BILGI</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>BILGI</code></td><td class="ctr"><code>BILGI</code> (&lt;0,56)</td></tr>
    <tr><td><code>edebi</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>P1</code></td><td class="ctr"><code>BILGI</code></td><td class="ctr"><code>P2</code></td><td class="ctr"><code>P2</code> (&lt;0,62)</td></tr>
  </tbody>
</table>
<p class="tbl-note">* Akademik metinde yalnızca art arda üç veya daha fazla cümle <code>-mAktAdIr</code> ile biterse <code>P2</code> uyarısı verilir. Boş satır sonrası konuşma çizgisi hiçbir bağlamda TDK hatası sayılmaz.</p>

<h2><span class="sec-no">4</span>Anlamı bozmadan düzeltmek</h2>
<p>
  Bir metnin AI izini temizlerken en pahalı hata, cümleyi güzelleştirme uğruna olguyu veya
  olumsuzluk kutbunu değiştirmektir. <code>validate_preservation.py</code> dokuz yapısal kontrolü
  sıfır bağımlılıkla yürütür: sayı, ölçek ve birim eşleşmeleri (<i>14 dakika</i> ve <i>14 saat</i>,
  <i>5 milyon</i> ve <i>5 milyar</i>, yazıyla sayılar), iki sayı arasındaki bağlam takası, kod
  blokları ve satır içi kodun birebirliği, sondaki noktalama temizlenmiş URL'ler, doğrudan
  alıntılar, Türkçe ay ve gün adları, özel adlar, olumsuzluk kutbu (tablolar ve <code>&gt;</code>
  blokları dahil) ve ihtiyat ifadelerinin sayıca korunması.
</p>
<p>
  Kendi testlerimizde ve dış incelemelerde regex'in çabucak tıkandığı yerler ortaya çıktı.
  <i>"Parolayı değiştirme."</i> cümlesindeki olumsuz emir eki <code>-mA</code> ile
  <i>"değiştirme işlemi"</i> tamlamasındaki ad-fiil aynı yazılır. Bunu ayırmak için
  <code>morph_backend.py</code> içinde bağlam duyarlı kural tabanlı bir çözümleyici ve isteğe
  bağlı Zeyrek bağlantısı (<code>--bicimbilim</code>) eklendi. Benzer şekilde
  <i>kalmayıp</i> retorik kalıbı, <i>ölçeklenebilir</i> ile <i>sürdürülebilir</i> gibi
  sözlükselleşmiş sıfatların yanlışlıkla ihtiyat sayılması, emoji sonrası ilk kelimenin özel ad
  sanılması ve cümle başına taşınan <i>Redis</i> gibi bir özel adın kayıp raporlanması da gerçek
  örneklerde yakalanıp düzeltildi.
</p>
<p>
  Yine de deterministik bir kontrolün <code>GECTI</code> dönmesi anlamın bütünüyle korunduğunu
  garanti etmez. Parafraz edilmiş çelişkiler veya kaynakta olmayan soyut eklemeler için iki ek
  katman tanımlıdır: isteğe bağlı SummaC-ZS tarzı çok dilli NLI denetimi (<code>--nli</code>,
  varsayılan model <code>mDeBERTa-v3-base-mnli-xnli</code>; Laban vd., 2022) ve
  <code>SKILL.md</code> içindeki FActScore (Min vd., 2023) esinli atomik iddia doğrulama adımı.
  Son adımda her yeni iddia kaynak cümleye eşlenir; karşılığı yoksa silinir.
</p>

<h2><span class="sec-no">5</span>Ölçüm: sentetik skorun yanılttığı yerler</h2>
<p>
  İlk sürümlerde 40 paragraflık sentetik regresyon derleminde (<code>evals/derlem.json</code>)
  <code>F1 = 1,000</code> elde ediliyordu. Güven verici görünen bu sayı gerçeği yansıtmıyordu;
  çünkü örneklerin çoğu zaten sözlükteki kalıplarla kurulmuştu. Bunun üzerine
  <code>evals/kor_derlem_olustur.py</code> betiğiyle ChatGPT öncesi tarihli iki açık kaynaktan
  34 gerçek Türkçe insan metni toplandı: Türkçe Vikipedi'den 22 paragraf
  (<code>rvstart=2022-10-31T23:59:59Z</code>, CC BY-SA 4.0) ve OpenAlex'ten 2015–2021 yıllarına
  ait 12 Türkçe akademik özet. Karşılarına 24 açık ve nötr üsluplu yapay paragraf eklendi.
  Sonuçlar Tablo 3'tedir.
</p>

<table class="booktabs">
  <caption>Tablo 3. Sentetik regresyon seti ile 2022 öncesi kör derlem sonuçlarının karşılaştırması.</caption>
  <thead>
    <tr>
      <th>Veri seti</th>
      <th class="num">Kayıt</th>
      <th class="ctr">TP / FP / TN / FN</th>
      <th class="num">İnsan FPR</th>
      <th class="num">Precision</th>
      <th class="num">Recall</th>
      <th class="num">F1</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>evals/derlem.json</code> (sentetik)</td>
      <td class="num">40</td>
      <td class="ctr">21 / 0 / 19 / 0</td>
      <td class="num">0,000</td>
      <td class="num">1,000</td>
      <td class="num">1,000</td>
      <td class="num">1,000</td>
    </tr>
    <tr>
      <td><code>evals/kor_derlem.json</code> (kör)</td>
      <td class="num">58</td>
      <td class="ctr">11 / 1 / 33 / 13</td>
      <td class="num">0,029</td>
      <td class="num">0,917</td>
      <td class="num">0,458</td>
      <td class="num">0,611</td>
    </tr>
  </tbody>
</table>

<p>
  Kör setteki 34 insan metninden yalnızca biri yanlış alarm üretti (<code>oa_04</code>, 2020 tarihli
  akademik özet; içindeki <i>"sadece niceliğin değil, aynı zamanda"</i> ifadesi <code>P0</code>
  aldı). Log-odds incelemesi (Kobak vd., 2025) <i>derinlemesine</i> sözcüğünün üç ayrı 2015–2021
  özetinde geçtiğini gösterdi; bu da onu <code>P0</code>'dan <code>P2</code>'ye indirme kararını
  doğruladı. Model metinlerinde öne çıkan aşırı frekanslı ikililer ise <i>aynı zamanda</i>
  (<i>z</i> = +3,61), <i>bununla birlikte</i> (<i>z</i> = +2,98), <i>sonuç olarak</i>
  (<i>z</i> = +2,62) ve <i>kritik bir</i> (<i>z</i> = +2,62) oldu.
</p>
<p>
  Duyarlılığın 0,458'de kalması şaşırtıcı değil. Kaçan 13 örneğin tamamı 28–42 sözcüklük kısa ve
  klişesiz paragraflardı. Düşük yanlış alarm önceliğiyle çalışan bir kural tarayıcısı, nötr üsluplu
  kısa bir AI paragrafını yakalayamaz. Aynı sebeple puanın sıfıra inmesi de yeniden yazımın iyi
  olduğunu kanıtlamaz. <code>evals/lamp_tr_degerlendir.py</code> (Chakrabarty vd., 2025) otomatik
  farkı raporlar; ancak son yargı için dört örnek çiftinde insan değerlendirme alanları bilerek
  boş bırakılmıştır (Tablo 4).
</p>

<table class="booktabs">
  <caption>Tablo 4. LAMP-TR önce/sonra otomatik ölçüm özeti (etiketsiz insan puanı bekleniyor).</caption>
  <thead>
    <tr>
      <th>Kimlik</th>
      <th>Bağlam</th>
      <th class="ctr">Önce &rarr; Sonra</th>
      <th class="num">&Delta; Puan</th>
      <th class="ctr">MATTR-50</th>
      <th class="ctr">Korunum</th>
      <th class="ctr">İnsan</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>lamp_01</code></td><td><code>blog</code></td><td class="ctr">100 &rarr; 0</td><td class="num">&minus;100</td><td class="ctr">0,940 &rarr; 1,000</td><td class="ctr"><code>GECTI</code></td><td class="ctr">bekliyor</td></tr>
    <tr><td><code>lamp_02</code></td><td><code>teknik</code></td><td class="ctr">50 &rarr; 0</td><td class="num">&minus;50</td><td class="ctr">1,000 &rarr; 1,000</td><td class="ctr"><code>GECTI</code></td><td class="ctr">bekliyor</td></tr>
    <tr><td><code>lamp_03</code></td><td><code>kurumsal</code></td><td class="ctr">54 &rarr; 0</td><td class="num">&minus;54</td><td class="ctr">0,971 &rarr; 1,000</td><td class="ctr"><code>GECTI</code></td><td class="ctr">bekliyor</td></tr>
    <tr><td><code>lamp_04</code></td><td><code>sosyal-medya</code></td><td class="ctr">56 &rarr; 0</td><td class="num">&minus;56</td><td class="ctr">0,970 &rarr; 1,000</td><td class="ctr"><code>GECTI</code></td><td class="ctr">bekliyor</td></tr>
  </tbody>
</table>

<h2 style="break-before: page;"><span class="sec-no">6</span>Kısa kullanım ve API özeti</h2>
<p>
  Çekirdek <code>pip install -e .</code> ile kurulur; isteğe bağlı olarak
  <code>.[morph]</code> (Zeyrek) ve <code>.[nli]</code> (<code>transformers</code>,
  <code>torch</code>) ekstraları eklenebilir. Tüm dönüş şemaları, protokol tanımları ve çıkış
  kodları <code>docs/API-REFERANSI.md</code> dosyasındadır.
</p>

<pre>from tr_unslop import analiz_et, korunum_dogrula

rapor = analiz_et("Bu araç önemli bir dönüm noktası olabilir.", baglam="blog")
print(rapor["slop_puani"], rapor["derece"], rapor["metrikler"]["mattr_50"])

kor = korunum_dogrula(
    "Parolayı değiştirme. Yanıt süresi 14 dakika.",
    "Parolayı değiştir. Yanıt süresi 14 saat.",
    bicimbilim=False,   # True -&gt; ZeyrekCozumleyici
    nli=False,          # True -&gt; SummaC-ZS mDeBERTa
)
print(kor["durum"], kor["uyarilar"])</pre>

<p class="noindent">
  Komut satırında tek dosya (<code>tr-unslop --dosya metin.md --baglam blog</code>), JSON çıktı
  (<code>--format json</code>), çoklu dosya CI/<code>pre-commit</code> kapısı
  (<code>tr-unslop --kati a.md b.md</code>) ve korunum karşılaştırması
  (<code>--karsilastir eski.txt --kati</code>) desteklenir. Paket <code>.pre-commit-hooks.yaml</code>
  ve Trusted Publishing iş akışıyla birlikte gelir; <code>tests/</code> altında 38 birim testi
  ve bilinen açıkları belgeleyen 10 beklenen başarısızlık vakası koşar.
</p>

<h2><span class="sec-no">7</span>Kaynakça</h2>
<ol class="refs">
  <li>Bao, G., Zhao, Y., Teng, Z., Yang, L. ve Zhang, Y. (2024). Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature. arXiv:2310.05130.</li>
  <li>Chakrabarty, T., Laban, P., Agarwal, D., Muresan, S. ve Wu, C.-S. (2024). Art or Artifice? Large Language Models and the False Promise of Creativity. CHI 2024. arXiv:2309.14556.</li>
  <li>Chakrabarty, T. vd. (2025). Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits. CHI 2025. arXiv:2409.14509.</li>
  <li>Çöltekin, Ç. (2010). A Freely Available Morphological Analyzer for Turkish (TRmorph). LREC 2010.</li>
  <li>Hans, A. vd. (2024). Spotting LLMs With Binoculars: Zero-Shot Detection of Machine-Generated Text. arXiv:2401.12070.</li>
  <li>Kobak, D., González-Márquez, R., Horvát, E.-Á. ve Lause, J. (2025). Delving into LLM-assisted writing in biomedical publications through excess vocabulary. <i>Science Advances</i>, 11(27). doi:10.1126/sciadv.adt3813.</li>
  <li>Laban, P., Schnabel, T., Bennett, P. N. ve Hearst, M. A. (2022). SummaC: Re-Visiting NLI-based Models for Inconsistency Detection in Summarization. <i>TACL</i>. arXiv:2111.09525.</li>
  <li>Liang, W., Yuksekgonul, M., Mao, Y., Wu, E. ve Zou, J. (2023). GPT detectors are biased against non-native English writers. <i>Patterns</i>. arXiv:2304.02819.</li>
  <li>Liang, W. vd. (2024). Mapping the Increasing Use of LLMs in Scientific Papers. arXiv:2404.01268.</li>
  <li>Macko, D. vd. (2023). MULTITuDE: Large-Scale Multilingual Machine-Generated Text Detection Benchmark. arXiv:2310.13606.</li>
  <li>Min, S. vd. (2023). FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation. EMNLP 2023. arXiv:2305.14251.</li>
  <li>Mitchell, E., Lee, Y., Khazatsky, A., Manning, C. D. ve Finn, C. (2023). DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature. arXiv:2301.11305.</li>
  <li>Ozdemir, O. (2026). From Perceptions To Evidence: Detecting AI-Generated Content In Turkish News Media With A Fine-Tuned Bert Classifier. arXiv:2602.13504.</li>
  <li>Sourati, Z., Ziabari, A. S. ve Dehghani, M. (2025). The Homogenizing Effect of Large Language Models on Human Expression and Thought. arXiv:2508.01491.</li>
  <li>Türk, U. vd. (2022). Resources for Turkish Dependency Parsing: Introducing the BOUN Treebank and the BoAT Annotation Tool. <i>Language Resources and Evaluation</i>, 56(1), 259–307.</li>
  <li>Wang, Y. vd. (2024). M4GT-Bench: Evaluation Benchmark for Black-Box Machine-Generated Text Detection. arXiv:2402.11175.</li>
  <li>Zha, Y., Yang, Y., Li, R. ve Hu, Z. (2023). AlignScore: Evaluating Factual Consistency with a Unified Alignment Function. ACL 2023. arXiv:2305.16739.</li>
</ol>

<div class="foot-line">
  BibTeX kayıtları <code>docs/referanslar.bib</code> ve yazılım atıf bilgisi <code>CITATION.cff</code>
  dosyasındadır. Bu PDF <code>python docs/teknik_rapor_uret.py</code> ile yeniden üretilir.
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
