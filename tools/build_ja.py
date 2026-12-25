#!/usr/bin/env python3
"""Build ja/index.html from index.html.

index.html (English) is the only page edited by hand. After changing it, update
the matching line in JA below and run:  python3 tools/build_ja.py
The build stops if an English text below is no longer in index.html, and lists
any English text that has no Japanese yet.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (English exactly as in index.html, Japanese)
JA = [
    # page setup
    ('<html lang="en">', '<html lang="ja">'),
    ('<title>SLASH — AI Film Production, Tokyo</title>', '<title>SLASH — AI映像制作プロダクション（東京）</title>'),
    ('<meta name="description" content="SLASH is a Tokyo-based AI film production company with deep roots in classical film production and feature-film VFX. Commercials, films and hybrid live-action + AI productions, plus event production and light installations.">',
     '<meta name="description" content="SLASHは、実写の映像制作と長編映画のVFXをルーツに持つ、東京のAI映像制作プロダクションです。CM、映画、実写とAIのハイブリッド制作に加え、イベント制作やライトインスタレーションも手がけます。">'),
    ('<meta property="og:title" content="SLASH — AI Film Production, Tokyo">', '<meta property="og:title" content="SLASH — AI映像制作プロダクション（東京）">\n<meta property="og:locale" content="ja_JP">'),
    ('content="AI film production built on real filmmaking. Commercials, films and hybrid live-action + AI productions, led by creative director and AI / VFX supervisor Artem Skiy."',
     'content="本物の映像技術で、AI映像をつくる。クリエイティブディレクター兼AI／VFXスーパーバイザーのアルテム・スキーが率い、CM、映画、実写とAIのハイブリッド制作を手がけます。"'),
    ('<meta property="og:url" content="https://slash.show/">', '<meta property="og:url" content="https://slash.show/ja/">'),
    ('<link rel="canonical" href="https://slash.show/">', '<link rel="canonical" href="https://slash.show/ja/">'),
    ('&family=Instrument+Serif:ital@0;1&display=swap', '&family=Instrument+Serif:ital@0;1&family=Noto+Sans+JP:wght@400;500;600;800&family=Shippori+Mincho:wght@400;500&display=swap'),

    # nav
    ('aria-label="SLASH home"', 'aria-label="SLASH ホーム"'),
    ('<a href="./" hreflang="en" lang="en" aria-current="true">EN</a><a href="ja/" hreflang="ja" lang="ja">日本語</a>',
     '<a href="../" hreflang="en" lang="en">EN</a><a href="./" hreflang="ja" lang="ja" aria-current="true">日本語</a>'),
    ('<a href="#work">Film</a>', '<a href="#work">映像</a>'),
    ('<a href="#events">Events</a>', '<a href="#events">イベント</a>'),
    ('<a href="#installations">Art</a>', '<a href="#installations">アート</a>'),
    ('<a href="#studio">Studio</a>', '<a href="#studio">スタジオ</a>'),
    ('<a href="#capabilities">Capabilities</a>', '<a href="#capabilities">できること</a>'),
    ('<a href="#about">About</a>', '<a href="#about">代表紹介</a>'),
    ('<a href="#contact">Contact</a>', '<a href="#contact">お問い合わせ</a>'),

    # hero
    ('▶ Play', '▶ 再生'),
    ('SLASH — AI Film Production · Tokyo', 'SLASH — AI映像制作 · 東京'),
    ('<span class="nw">AI filmmaking,</span><br><span class="nw">built on <em>real</em> film&nbsp;craft.</span>',
     '<span class="nw">AI映像制作を、</span><br><span class="nw"><em>本物の</em>映像技術で。</span>'),
    ("SLASH makes commercials and films with AI. We are led by a director with a background in feature-film VFX and years of live-action production for global brands. We bring a film set's discipline to AI, so every shot is consistent, controlled and finished to broadcast and cinema standard.",
     'SLASHは、AIでCMや映画をつくる映像制作プロダクションです。率いるのは、長編映画のVFX出身で、グローバルブランドの実写制作を長年手がけてきたディレクター。撮影現場で培った精度をAIに持ち込み、すべてのカットを一貫したルックで、放送・劇場品質に仕上げます。'),
    ('data-title="SLASH — Showreel 2026"', 'data-title="SLASH — ショーリール 2026"'),
    ('</span> Watch the reel</button>', '</span> リールを見る</button>'),
    ('Start a project</a>', 'プロジェクトを相談する</a>'),
    ('aria-label="What we do"', 'aria-label="事業内容"'),
    ('AI film &amp; commercials <span', 'AI映像・CM <span'),
    ('Event production <span', 'イベント制作 <span'),
    ('Art installations <span', 'アートインスタレーション <span'),

    # studio
    ('>The studio<', '>スタジオについて<'),
    ('<span class="nw">Film production, VFX&nbsp;and&nbsp;AI.</span><br><em class="nw">One team, one pipeline.</em>',
     '<span class="nw">映像制作も、VFXも、AIも。</span><br><em class="nw">ひとつのチームで。</em>'),
    ("Most AI studios start from prompts. We start from the shot. SLASH plans, shoots and finishes like a traditional production company, then uses AI where it gives you scale, speed and images you couldn't afford otherwise. The result looks like cinema, not like a demo.",
     '多くのAIスタジオはプロンプトから始めます。私たちは「カット」から始めます。企画、撮影、仕上げまでの進め方は従来の制作会社と同じ。そのうえで、スケールやスピード、これまでの予算では難しかった映像が必要なところにAIを使います。目指すのは、AIのデモではなく、映画として成立する映像です。'),
    ('<h3>AI production, first</h3><p>AI-native commercials, short films and hybrid features. We build look development, characters and worlds, then hold them consistent from the first frame to the last. That consistency is the hardest problem in AI filmmaking.</p>',
     '<h3>まず、AI映像制作</h3><p>AIを前提としたCM、短編、ハイブリッド長編。ルック、キャラクター、世界観をつくり込み、最初のフレームから最後まで一貫性を保ちます。この一貫性こそ、AI映像でもっとも難しい課題です。</p>'),
    ('<h3>Feature-film VFX roots</h3><p>Our foundation is feature-film VFX: compositing, CG and finishing. Every AI shot goes through a real post pipeline in Nuke and the grade, and is delivered as a clean 4K master.</p>',
     '<h3>長編映画のVFXがルーツ</h3><p>土台にあるのは、合成、CG、仕上げといった長編映画のVFX技術です。AIカットもすべて、Nukeでの合成からグレーディングまで本格的なポストプロダクションを通し、クリーンな4Kマスターで納品します。</p>'),
    ('<h3>Classic production, too</h3><p>A full live-action commercial production in Tokyo, with directing, crew, shooting and post. We work with Amazon, Suzuki, Range Rover, G-SHOCK, Chivas and many more. When the job calls for a camera, we bring one.</p>',
     '<h3>実写の制作も</h3><p>演出、スタッフィング、撮影、ポストプロダクションまで、東京で実写CMをフルサポート。Amazon、Suzuki、Range Rover、<span class="nw">G-SHOCK</span>、Chivasなど、数多くのブランドとご一緒しています。カメラが必要な仕事なら、カメラを回します。</p>'),

    # work
    ('>Selected work<', '>主な作品<'),
    ('AI films &amp; <em>commercials</em>', 'AI映像と<em>CM</em>'),
    ('data-f="all">All<', 'data-f="all">すべて<'),
    ('data-f="commercial">Commercials<', 'data-f="commercial">CM<'),
    ('data-f="film">Films &amp; music<', 'data-f="film">映画・音楽<'),
    ('Full archive on Vimeo ↗', 'Vimeoですべての作品を見る ↗'),

    # capabilities
    ('<div class="label reveal">Capabilities</div>', '<div class="label reveal">できること</div>'),
    ('<span class="nw">From first look</span><br><span class="nw">to <em>final master.</em></span>',
     '<span class="nw">最初のルックから、</span><br><span class="nw"><em>最終マスターまで。</em></span>'),
    ('<h3>Look development</h3><p>We design worlds, characters, creatures and props as locked visual references before production starts, so the AI output stays on-model across hundreds of shots.</p>',
     '<h3>ルックデベロップメント</h3><p>世界観、キャラクター、クリーチャー、小道具のデザインを制作開始前に固め、ビジュアルの基準として確定します。数百カットにわたっても、AIの出力がデザインからぶれません。</p>'),
    ('<h3>Hybrid live-action + AI</h3><p>We shoot actors on a grey box stage or a practical set, then replace and extend the world with AI while keeping the real performance. Lighting plans are built with your DOP and gaffer.</p>',
     '<h3>実写＋AIのハイブリッド</h3><p>グレーボックスのステージや実際のセットで俳優を撮影し、本物の演技を残したまま、AIで背景や世界を置き換え、広げます。照明プランは撮影監督、照明技師の方と一緒に組み立てます。</p>'),
    ('<h3>On-set AI supervision</h3><p>An AI director and supervisor works on set with live AI previews, so shots are approved before the crew moves on. AI post starts on the dailies during the shoot.</p>',
     '<h3>現場でのAIスーパーバイズ</h3><p>AIディレクター兼スーパーバイザーが現場に入り、AIプレビューをその場で確認。次のカットに進む前にOKを出せます。撮影期間中から、デイリー素材を使ってAIのポスト作業を始めます。</p>'),
    ('<h3>AI previs &amp; storyboards</h3><p>Moving previs of key sequences before the shoot, so the director, client and crew all see the same film early.</p>',
     '<h3>AIプリビズ・絵コンテ</h3><p>重要なシーンを撮影前に動くプリビズで可視化。監督、クライアント、スタッフが早い段階で同じ完成イメージを共有できます。</p>'),
    ('<h3>VFX finishing</h3><p>Senior compositing in Nuke, clean-up, grading and 4K masters. AI shots are finished to the same standard as any VFX shot.</p>',
     '<h3>VFX仕上げ</h3><p>経験豊富なコンポジターによるNukeでの合成、クリーンアップ、グレーディング、4Kマスター制作。AIカットも、通常のVFXカットと同じ基準で仕上げます。</p>'),
    ('<h3>Asset libraries &amp; marketing</h3><p>Reusable asset libraries for sequels and series, plus teasers, key art and social cutdowns made from the same pipeline.</p>',
     '<h3>アセットライブラリと宣伝素材</h3><p>続編やシリーズで再利用できるアセットライブラリを構築。ティザー、キービジュアル、SNS用の短尺版も同じ工程から制作します。</p>'),

    # models
    ('>How we work with you<', '>ご依頼のかたち<'),
    ('Three ways <em class="nw">to engage.</em>', '選べる、<em class="nw">3つの体制。</em>'),
    ('For features, series and big campaigns, we plug into your production at the level you need, from a remote AI team to a full AI studio on set.',
     '長編映画、シリーズ、大型キャンペーンに。リモートのAIチームから、撮影現場に常設するフルAIスタジオまで、必要な規模で制作に加わります。'),
    ('01 · Remote<', '01 · リモート<'),
    ('<h3>AI post team</h3><p>The lowest cost. We take your footage and deliver the AI shots remotely.</p><ul><li>Look development</li><li>Grey box shooting guide for your DOP</li><li>AI production of all hybrid shots</li></ul>',
     '<h3>AIポストチーム</h3><p>もっとも費用を抑えられるプラン。撮影素材をお預かりし、AIカットをリモートで制作、納品します。</p><ul><li>ルックデベロップメント</li><li>撮影監督向けグレーボックス撮影ガイド</li><li>全ハイブリッドカットのAI制作</li></ul>'),
    ('02 · On-set hybrid<', '02 · オンセット・ハイブリッド<'),
    ('<h3>AI on set</h3><p>Shots are approved on set, lighting is right the first time, and post starts during the shoot.</p><ul><li>Everything in Remote</li><li>AI director / supervisor on set</li><li>Live AI previews &amp; dailies-driven post</li></ul>',
     '<h3>現場にAIチーム</h3><p>カットのOKはその場で。照明も最初から正しく決まり、撮影中にポスト作業が始まります。</p><ul><li>「リモート」のすべての内容</li><li>AIディレクター／スーパーバイザーの現場参加</li><li>現場でのAIプレビューと、デイリーからのポスト作業</li></ul>'),
    ('03 · Full AI studio<', '03 · フルAIスタジオ<'),
    ('<h3>End-to-end</h3><p>More is locked on set, so post goes into polish. This includes previs, finishing and marketing.</p><ul><li>Everything in On-set hybrid</li><li>AI previs &amp; on-set AI station</li><li>Nuke finishing, 4K masters, asset library</li></ul>',
     '<h3>企画から納品まで一貫</h3><p>現場でより多くを確定させ、ポストでは磨き上げに集中できます。プリビズ、仕上げ、宣伝素材まで含みます。</p><ul><li>「オンセット・ハイブリッド」のすべての内容</li><li>AIプリビズと現場AIステーション</li><li>Nukeでの仕上げ、4Kマスター、アセットライブラリ</li></ul>'),

    # events
    ('<div class="label reveal">Event production</div>', '<div class="label reveal">イベント制作</div>'),
    ('<span class="nw">Festivals, parties</span><br><em class="nw">and brand events.</em>',
     '<span class="nw">フェス、パーティー、</span><br><em class="nw">ブランドイベント。</em>'),
    ('We design and run events from the first site visit to load-out: concept, stage and space design, lighting, lasers and crew. We also put on our own festival, INTERGALACTIC.',
     '最初の会場下見から撤収まで、イベントの設計と運営を担います。コンセプト、ステージと空間のデザイン、照明、レーザー、スタッフの手配まで。自社フェスティバル「INTERGALACTIC」も主催しています。'),
    ('alt="Blue laser light fanning over the forest site at night, with the INTERGALACTIC logo drawn in laser above a lit wooden pavilion"',
     'alt="夜の森の会場に広がる青いレーザー光と、木造パビリオンの上にレーザーで描かれたINTERGALACTICのロゴ"'),
    ('Our boutique art and music festival in Japan. Two nights and two stages, with custom light installations, lasers and live acts built around each venue.',
     '日本で開催する、小規模でこだわりのアート＆ミュージックフェスティバル。2晩、2ステージ。会場ごとにつくり込むオリジナルのライトインスタレーション、レーザー、ライブアクト。'),
    ('alt="Beams of blue laser light over the crowd and main stage"', 'alt="観客とメインステージの上を走る青いレーザー光"'),
    ('Oct 2026 · Ooba Camp Village, Tokyo', '2026年10月 · おおばキャンプ村（東京）'),
    ('alt="DJ framed by banks of white LED bars under a green laser"', 'alt="緑のレーザーの下、白いLEDバーに囲まれたDJ"'),
    ('Apr &amp; Jun 2026 · Utopia/Dystopia, Shibuya', '2026年4月・6月 · UTOPIA/DYSTOPIA（渋谷）'),
    ('alt="Red and blue lasers crossing above the DJ booth"', 'alt="DJブースの上で交差する赤と青のレーザー"'),
    ('Oct 2025 · Ooba Camp Village, Tokyo', '2025年10月 · おおばキャンプ村（東京）'),
    ('alt="Green laser drawing across a hillside above a crowd at night"', 'alt="夜、観客の頭上の山肌に描かれた緑のレーザー"'),
    ('May 2025 · Beach rave, Chiba', '2025年5月 · ビーチレイヴ（千葉）'),
    ('alt="Car lit red among vertical LED tubes and haze in a warehouse"', 'alt="倉庫のスモークの中、縦に並ぶLEDチューブに囲まれ赤く照らされた車"'),
    ('Apr 2026 · Shin-Kiba Garden Factory, Tokyo · Lighting, lasers and LED installations', '2026年4月 · GARDEN新木場FACTORY（東京） · 照明、レーザー、LEDインスタレーション'),
    ('<b>Concept &amp; space design</b>Stages, chill areas and art zones planned around the venue.', '<b>コンセプト・空間デザイン</b>会場に合わせて、ステージ、チルエリア、アートゾーンを設計します。'),
    ('<b>Lighting, lasers &amp; LED</b>Designed, installed and operated by our own crew.', '<b>照明・レーザー・LED</b>デザインから設置、オペレートまで自社チームが行います。'),
    ('<b>Production &amp; crew</b>Planning, schedule, load-in, show running and load-out.', '<b>制作・運営</b>企画、スケジュール、搬入、本番の進行、搬出まで。'),
    ('<b>Film &amp; content</b>AI visuals, teasers and aftermovies from our film team.', '<b>映像・コンテンツ</b>AIビジュアル、ティザー、アフタームービーを映像チームが制作します。'),

    # installations
    ('<div class="label reveal">Art installations</div>', '<div class="label reveal">アートインスタレーション</div>'),
    ('<span class="nw">We turn spaces</span><br><em class="nw">into light.</em>', '<span class="nw">空間を、</span><br><em class="nw">光に変える。</em>'),
    ('Light sculpture, projection mapping and interactive pieces for festivals, venues and brands. We make them with ENTROPY, the Tokyo collective of light, sound and code that Artem is a member of.',
     'フェスティバル、会場、ブランドのための光の彫刻、プロジェクションマッピング、インタラクティブ作品。アルテム・スキーがメンバーとして参加する、光・音・コードの東京のコレクティブ「ENTROPY」とともに制作しています。'),
    ('alt="Green and orange light covering a sea cliff at dusk"', 'alt="夕暮れの海辺の崖を覆う緑とオレンジの光"'),
    ('<div class="t">Sea cliff in light</div><div class="c">First Contact, Chiba, 2025</div>', '<div class="t">光をまとう海の崖</div><div class="c">First Contact（千葉）、2025年</div>'),
    ('alt="Two projected ballet dancers made of points of light"', 'alt="光の点で描かれた2人のバレエダンサーの投影"'),
    ('<div class="t">Projected dancers</div><div class="c">Planetfall, Tokyo, 2026</div>', '<div class="t">投影されたダンサー</div><div class="c">Planetfall（東京）、2026年</div>'),
    ('alt="Suspended sculpture of LED tubes in blue haze"', 'alt="青いスモークの中に吊られたLEDチューブの彫刻"'),
    ('<div class="t">LED tube sculpture</div><div class="c">Light and haze</div>', '<div class="t">LEDチューブの彫刻</div><div class="c">光とスモーク</div>'),
    ('alt="Large ring of LED light behind a DJ"', 'alt="DJの背後で光る大きなLEDリング"'),
    ('<div class="t">LED ring</div><div class="c">Planetfall main stage, 2026</div>', '<div class="t">LEDリング</div><div class="c">Planetfall メインステージ、2026年</div>'),
    ('alt="Motorcycle surrounded by magenta LED tubes"', 'alt="マゼンタ色のLEDチューブに囲まれたバイク"'),
    ('<div class="t">Neon and haze set</div><div class="c">CKB Preparty, 2026</div>', '<div class="t">ネオンとスモークのセット</div><div class="c">CKB Preparty、2026年</div>'),
    ('alt="Phone controlling a live 3D point cloud"', 'alt="リアルタイムの3D点群を操作するスマートフォン"'),
    ('<div class="t">Point-cloud app</div><div class="c">Interactive, controlled by phone</div>', '<div class="t">点群アプリ</div><div class="c">スマートフォンで操作するインタラクティブ作品</div>'),
    ('Planetfall and Forest Colony photos by Walker.', 'Planetfall、Forest Colonyの写真：Walker'),

    # about
    ('<div class="label reveal">About</div>', '<div class="label reveal">代表紹介</div>'),
    ('Artem Skiy,<br><em>founder &amp; <span class="nw">creative director.</span></em>', '<span class="nw">アルテム・スキー</span><br><em>代表・<span class="nw">クリエイティブ</span><wbr><span class="nw">ディレクター</span></em>'),
    ('>Based in</div><div class="v">Tokyo, Japan<', '>拠点</div><div class="v">東京<'),
    ('>Roles</div><div class="v">Creative director · Film director · AI&nbsp;/&nbsp;VFX artist &amp;&nbsp;supervisor<',
     '>役割</div><div class="v">クリエイティブディレクター · 映像監督 · AI／VFXアーティスト、スーパーバイザー<'),
    ('>Background</div><div class="v">15 years as a commercial director and in VFX<', '>経歴</div><div class="v">CMディレクターおよびVFXで15年<'),
    ('>Languages</div><div class="v">English · Russian · Japanese<', '>対応言語</div><div class="v">英語 · ロシア語 · 日本語<'),
    ('SLASH is led by Artem Skiy, a Russian-Canadian director based in Tokyo who came to directing from feature-film visual effects.',
     'SLASHを率いるのは、東京を拠点に活動するロシア系カナダ人ディレクター、アルテム・スキー（Artem Skiy）。長編映画のVFXから演出の道に進みました。'),
    ('After years in VFX for feature films, Artem moved into commercials and built a portfolio with major international brands. He is known for combining CGI, AI-generated imagery and striking cinematography in work that feels modern but still cinematic.',
     '長編映画のVFXに長年携わったのちCMの世界へ移り、世界的なブランドの作品を数多く手がけてきました。CGI、AI生成映像、印象的な撮影を組み合わせた、現代的でありながら映画的な作風で知られています。'),
    ('Today he works with AI tools at the centre of production. He guides and shapes AI output so that every project has a clear, consistent visual identity, which is one of the key challenges in AI filmmaking. His short film <em>Useless</em> and his campaign for Bavaria show what that looks like on screen.',
     '現在はAIツールを制作の中心に据えています。AIの出力を導き、磨き上げ、どのプロジェクトにも明確で一貫したビジュアルを与えること。それはAI映像制作の大きな課題のひとつです。その成果は、短編映画『Useless』とBavariaのキャンペーンでご覧いただけます。'),
    ('Away from the screen, he runs the INTERGALACTIC festival and builds light installations with the ENTROPY collective.',
     '映像以外では、フェスティバル「INTERGALACTIC」を主催し、コレクティブ「ENTROPY」とともにライトインスタレーションを制作しています。'),
    ('SLASH brings that together: the discipline of a film set, the precision of a VFX pipeline and the reach of AI.',
     '撮影現場の規律、VFXの精度、そしてAIの可能性。そのすべてをひとつにしたのがSLASHです。'),
    ("Brands we've worked with", 'これまでにご一緒したブランド'),

    # contact + footer
    ('<div class="label reveal">Contact</div>', '<div class="label reveal">お問い合わせ</div>'),
    ("Let's make<br>something <em>impossible.</em>", '不可能を、<br><em>かたちに。</em>'),
    ('>Email<', '>メール<'),
    ('>Phone<', '>電話<'),
    ('>+81 80 8883 0947<', '>080-8883-0947<'),
    ('>Studio</div><div class="v">Tokyo, Japan — working worldwide<', '>スタジオ</div><div class="v">東京（世界各地の案件に対応）<'),
    ('SLASH. AI film, events and light art.', 'SLASH. AI映像、イベント、ライトアート'),

    # players and gallery controls
    ('aria-label="Video player"', 'aria-label="動画プレーヤー"'),
    ('>Close ✕<', '>閉じる ✕<'),
    ('aria-label="Close gallery"', 'aria-label="ギャラリーを閉じる"'),
    ('aria-label="Previous photo"', 'aria-label="前の写真"'),
    ('aria-label="Next photo"', 'aria-label="次の写真"'),
    ("'Play clip: '", "'クリップを再生：'"),
    ('tag.textContent = `${n} photos`', 'tag.textContent = `写真${n}枚`'),
    ("`Open gallery: ${fig.querySelector('.t').textContent}, ${n} photos`", "`ギャラリーを開く：${fig.querySelector('.t').textContent}、写真${n}枚`"),

    # work list and hero captions
    ('"Short film"', '"短編映画"'),
    ('"Short film · documentary × AI"', '"短編 · ドキュメンタリー × AI"'),
    ('"Virtual production"', '"バーチャルプロダクション"'),
    ('"HANAMI","Film"', '"HANAMI","映像作品"'),
    ('"Film · Hype DC"', '"映像作品 · Hype DC"'),
    ('Chivas Regal feat. Elaiza Ikeda', 'Chivas Regal feat. 池田エライザ'),
    ('Useless — short film', 'Useless — 短編映画'),
    ('Bavaria — commercial', 'Bavaria — CM'),
    ('Chivas Regal — commercial', 'Chivas Regal — CM'),
    ('Yamaha — commercial', 'Yamaha — CM'),

    # gallery photo descriptions (read by screen readers)
    ('"Blue laser beams over the crowd and main stage"', '"観客とメインステージの上を走る青いレーザー"'),
    ('"INTERGALACTIC logo drawn in laser above the lit pavilion"', '"光るパビリオンの上にレーザーで描かれたINTERGALACTICのロゴ"'),
    ('"Guest laughing on the dance floor"', '"ダンスフロアで笑う来場者"'),
    ('"Guest in a cat-ear hat posing under the laser logo"', '"レーザーのロゴの下でポーズをとる、猫耳帽子の来場者"'),
    ('"DJ on the main stage in blue beams and haze"', '"青い光とスモークに包まれたメインステージのDJ"'),
    ('"Old television with a video game under a pink neon sign"', '"ピンクのネオンサインの下、ゲーム画面が映る古いテレビ"'),
    ('"Two dancers in glowing UV costumes"', '"UVライトで光る衣装の2人のダンサー"'),
    ('"The wooden main stage lit up in the forest at night"', '"夜の森に光る木造のメインステージ"'),
    ('"Guest in a floral shirt watching the lasers"', '"レーザーを見つめる花柄シャツの来場者"'),
    ('"DJ in front of a glowing LED ring"', '"光るLEDリングの前のDJ"'),
    ('"Green lasers crossing over the crowd"', '"観客の上で交差する緑のレーザー"'),
    ('"Friends by the DJ booth in candlelight"', '"キャンドルの灯りの中、DJブースのそばにいる友人たち"'),
    ('"INTERGALACTIC logo projected as points of light"', '"光の点で投影されたINTERGALACTICのロゴ"'),
    ('"Guests resting under blankets in red light"', '"赤い光の中、毛布にくるまって休む来場者"'),
    ('"Guest smiling on the dance floor"', '"ダンスフロアでほほえむ来場者"'),
    ('"People around a fire drum with the blue stage behind them"', '"青いステージを背に、焚き火のドラム缶を囲む人たち"'),
    ('"Mist and long shadows on the path through the site"', '"霧と長い影が落ちる会場の小道"'),
    ('"Daytime crowd dancing outdoors"', '"昼間、屋外で踊る観客"'),
    ('"Guests relaxing outside in the morning"', '"朝、外でくつろぐ来場者"'),
    ('"Morning at the pavilion with smoke rising from the fire"', '"朝のパビリオンと、焚き火から立ちのぼる煙"'),
    ('"DJ between banks of LED bars under a green laser fan"', '"扇状に広がる緑のレーザーの下、LEDバーに挟まれたDJ"'),
    ('"Crowd silhouettes in front of a blue ring of light"', '"青い光のリングの前に浮かぶ観客のシルエット"'),
    ('"DJ playing to a packed room in red light"', '"赤い光の中、満員のフロアに向けてプレイするDJ"'),
    ('"DJ under white lasers, in black and white"', '"白いレーザーの下のDJ（モノクロ）"'),
    ('"DJ silhouette with a green laser crossing the room"', '"DJのシルエットと、部屋を横切る緑のレーザー"'),
    ('"DJ smiling behind the decks in front of LED bars"', '"LEDバーを背に、デッキの前で笑うDJ"'),
    ('"Crowd dancing right at the DJ booth"', '"DJブースのすぐ前で踊る観客"'),
    ('"DJ reaching over the decks in red light"', '"赤い光の中、デッキに手を伸ばすDJ"'),
    ('"Crowd from behind in purple light"', '"紫の光に照らされた観客の後ろ姿"'),
    ('"Dancers on shoulders in the middle of the crowd"', '"観客の真ん中で肩車されて踊る人たち"'),
    ('"DJ in magenta light with blurred hands"', '"マゼンタ色の光の中、手の動きがぶれたDJ"'),
    ('"Hands and phones raised toward a blue laser fan"', '"扇状の青いレーザーに向けて掲げられた手とスマートフォン"'),
    ('"Red and blue lasers crossing above the DJ booth"', '"DJブースの上で交差する赤と青のレーザー"'),
    ('"Two guests in yellow jackets in front of a lit pagoda"', '"光る塔の前に立つ、黄色いジャケットの来場者2人"'),
    ('"DJ under a blue laser canopy"', '"頭上を覆う青いレーザーの下のDJ"'),
    ('"DJ smiling in red light"', '"赤い光の中で笑うDJ"'),
    ('"Wide red laser beams over the stage and crowd"', '"ステージと観客の上に広がる赤いレーザー"'),
    ('"Live act with a didgeridoo and sampler in blue light"', '"青い光の中、ディジュリドゥとサンプラーによるライブ"'),
    ('"Dancer in sunglasses, laughing"', '"笑いながら踊るサングラスの来場者"'),
    ('"Abstract red laser drawing in the trees"', '"木々に描かれた抽象的な赤いレーザー"'),
    ('"DJ surrounded by plants and glowing objects"', '"植物と光るオブジェに囲まれたDJ"'),
    ('"Guest laughing in blue light"', '"青い光の中で笑う来場者"'),
    ('"Yellow laser beams over the DJ"', '"DJの上を走る黄色いレーザー"'),
    ('"Silhouette with raised hands against red light"', '"赤い光を背に両手を上げるシルエット"'),
    ('"Green laser line drawn across the hillside above the crowd"', '"観客の頭上の山肌を横切る緑のレーザーの線"'),
    ('"Guests between tall LED tubes on the beach at night"', '"夜のビーチで、背の高いLEDチューブの間に立つ来場者"'),
    ('"Sunset behind the rocks on the beach"', '"ビーチの岩の向こうに沈む夕日"'),
    ('"Group sitting in a red tent under a mirror ball"', '"ミラーボールの下、赤いテントに座るグループ"'),
    ('"Purple and green laser fan over the dance floor"', '"ダンスフロアの上に広がる紫と緑のレーザー"'),
    ('"Dancer with a raised arm, LED tubes behind"', '"LEDチューブを背に腕を上げて踊る人"'),
    ('"DJ in violet light"', '"すみれ色の光の中のDJ"'),
    ('"Coloured laser light spilling over the grass"', '"草の上にこぼれる色とりどりのレーザー光"'),
    ('"Guests among LED tubes in green light"', '"緑の光の中、LEDチューブの間にいる来場者"'),
    ('"Friends in a red tent looking out to sea"', '"赤いテントから海を眺める友人たち"'),
    ('"People walking along the shore at dusk"', '"夕暮れの海岸を歩く人たち"'),
    ('"Rainbow over the sea in the morning"', '"朝の海にかかる虹"'),
    ('"Orange and green laser beams over the DJ and crowd"', '"DJと観客の上を走るオレンジと緑のレーザー"'),
    ('"Red sports car under a fan of red lasers"', '"扇状に広がる赤いレーザーの下の赤いスポーツカー"'),
    ('"Red car among magenta LED tubes on a wet-look floor"', '"濡れたように光る床の上、マゼンタ色のLEDチューブに囲まれた赤い車"'),
    ('"Red and blue beams over the main room"', '"メインフロアに広がる赤と青の光"'),
    ('"Car between green LED tubes in haze"', '"スモークの中、緑のLEDチューブに挟まれた車"'),
    ('"White and blue lasers above parked cars"', '"並んだ車の上を走る白と青のレーザー"'),
    ('"Dark car in red haze and LED tubes"', '"赤いスモークとLEDチューブの中の黒っぽい車"'),
    ('"White car with red underglow and an LED installation"', '"車体の下が赤く光る白い車とLEDインスタレーション"'),
    ('"Blue main room with a fan of red lasers"', '"赤いレーザーが広がる青いメインフロア"'),
]

# texts that repeat in the work and gallery lists
REPEATED = [
    ('"Commercial · ', '"CM · '),
    ('"Music video"', '"ミュージックビデオ"'),
    ('"Photos by Walker"', '"写真：Walker"'),
]

# names that stay in Latin letters on purpose
KEEP = {'SLASH', 'EN', 'AI', 'CM', 'G-SHOCK', 'INTERGALACTIC', 'Planetfall', 'The Station', 'Forest Colony', 'First Contact',
        'CKB Preparty', 'Useless', 'Vimeo', 'Instagram'}


class Untranslated(HTMLParser):
    """Collect visible text and labels with no Japanese in them."""
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.found = []

    def check(self, text):
        text = ' '.join(text.split())
        if re.search(r'[A-Za-z]{2}', text) and not re.search(r'[ぁ-んァ-ヶ一-龠]', text) \
                and text not in KEEP and not re.search(r'@|\.com', text):
            self.found.append(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('script', 'style') or self.skip or a.get('class') == 'clients reveal':
            self.skip += tag not in ('img', 'br', 'meta', 'link')
        for k in ('alt', 'aria-label', 'data-title'):
            self.check(a.get(k) or '')

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.check(data)


def main():
    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    problems = []
    for en, ja in JA:
        n = page.count(en)
        if n != 1:
            problems.append(f'found {n} times, expected once: {en}')
        page = page.replace(en, ja)
    for en, ja in REPEATED:
        if en not in page:
            problems.append(f'not found: {en}')
        page = page.replace(en, ja)
    if problems:
        sys.exit('index.html and tools/build_ja.py do not match:\n  ' + '\n  '.join(problems))

    page = re.sub(r'''(["'`])img/''', r'\1../img/', page)
    page = page.replace('<!DOCTYPE html>\n', '<!DOCTYPE html>\n<!-- Built from ../index.html by tools/build_ja.py. Do not edit by hand. -->\n', 1)

    out = ROOT / 'ja' / 'index.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding='utf-8')
    print(f'wrote {out.relative_to(ROOT)}')

    left = Untranslated()
    left.feed(page)
    for text in left.found:
        print('still in English:', text)


if __name__ == '__main__':
    main()
