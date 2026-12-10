# 8. Sınıf Matematik Ödev Takip Sistemi

Öğretmenlerin 8. sınıf matematik ödevlerini atadığı, öğrencilerin ilerlemesini Kanban panosunda takip ettiği küçük bir Flask uygulaması.
Ders projesi (**YZM6443 – Modern Yazılım Mühendisliği: Bulut ve DevOps**) kapsamında Git, otomatik test, CI/CD, Docker ve bulut dağıtımı süreçleriyle geliştirilmiştir.

| Bağlantı | Adres |
|---|---|
| GitHub deposu | https://github.com/pelda53/ogrenci-odev-takip-sistemi |
| Kanban panosu | `https://github.com/users/pelda53/projects/<no>` |
| Bulut uygulaması | `https://<uygulama-adi>.onrender.com` |
| CI/CD (Actions) | https://github.com/pelda53/ogrenci-odev-takip-sistemi/actions |

> `<...>` alanlarını kendi bağlantılarınla değiştir.

## Temel işlevler

1. **Kullanıcı girişi ve roller** – Öğretmen ve öğrenci olarak giriş; öğrenciler kendi hesabını açabilir.
2. **Ödev yönetimi (öğretmen)** – 8. sınıf matematik konularına bağlı ödev ekleme, listeleme, güncelleme, silme.
3. **İlerleme takibi (öğrenci)** – Her ödev için 0–10 arası ilerleme ve "teslim ettim" işareti.
4. **Kanban panosu** – Öğrenci: Yapılacak / Devam Ediyor / Tamamlandı (sürükle-bırak). Öğretmen: Süresi Dolan / Yaklaşan / İleri Tarihli.
5. **Sınıf istatistikleri** – Ortalama ilerleme, teslim eden öğrenci sayısı, süresi dolan ödevler ve ödev başına öğrenci listesi.

## Fonksiyonel gereksinimler

| No | Gereksinim |
|---|---|
| FR1 | Kullanıcı, rolüne uygun hesapla (öğretmen/öğrenci) giriş yapabilmeli; hatalı girişler reddedilmeli. |
| FR2 | Öğrenci kendi hesabını oluşturabilmeli (benzersiz kullanıcı adı, en az 4 karakter şifre). |
| FR3 | Yalnızca öğretmen ödev ekleyebilmeli, güncelleyebilmeli ve silebilmeli. |
| FR4 | Öğrenci yalnızca kendi ilerlemesini görebilmeli ve güncelleyebilmeli. |
| FR5 | Öğretmen tüm sınıfın ilerlemesini ve teslim durumlarını görebilmeli. |
| FR6 | Sistem `/health` ile sağlık durumunu bildirmeli ve olayları günlüğe yazmalı. |

## Hızlı başlangıç (yerel, SQLite)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python app.py                 # http://localhost:5001
```

İlk çalıştırmada `data/odevtakip.db` otomatik oluşur ve örnek veri yüklenir.

| Rol | Kullanıcı adı | Şifre |
|---|---|---|
| Öğretmen | `ogretmen` | `DEMO_PASSWORD` (varsayılan `1234`) |
| Öğrenci | `ayse`, `mehmet`, `zeynep`, `can`, `elif`, `burak` | `DEMO_PASSWORD` (varsayılan `1234`) |

> Üretimde `DEMO_PASSWORD` mutlaka değiştirilmelidir.

### Testler

```bash
pytest -v                                   # 23 test
pytest --cov=odevtakip --cov-report=term-missing
```

### Docker

```bash
docker compose up --build                   # http://localhost:8000
curl http://localhost:8000/health
docker compose logs -f app
```

Tek başına: `docker build -t odev-takip . && docker run -p 8000:8000 -e SECRET_KEY=gizli odev-takip`

### İsteğe bağlı: SQL Server ile çalıştırma

SQLite varsayılandır. SQL Server kullanmak için:

```bash
export MSSQL_SA_PASSWORD='GucluBirSifre!2026'
docker compose --profile mssql up -d mssql          # 1434 portunda
pip install -r requirements-mssql.txt               # ODBC Driver 18 de kurulu olmalı
DB_BACKEND=mssql DB_SERVER=localhost,1434 DB_PASSWORD="$MSSQL_SA_PASSWORD" python app.py
```

macOS'ta "OpenSSL library could not be loaded" hatası alırsan:
`DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/openssl@3/lib` değişkenini komutun başına ekle.

## Ortam değişkenleri

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `SECRET_KEY` | rastgele (uyarı verir) | Oturum imzalama anahtarı. Üretimde zorunlu. |
| `DB_BACKEND` | `sqlite` | `sqlite` veya `mssql` |
| `SQLITE_PATH` | `data/odevtakip.db` | SQLite dosya yolu (Docker: `/data/odevtakip.db`) |
| `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_DRIVER` | – | SQL Server bağlantısı |
| `SEED_DEMO` | `1` | Örnek öğrenci/ödev verisini yükler |
| `DEMO_PASSWORD` | `1234` | Öğretmen ve örnek öğrenci şifresi |
| `COOKIE_SECURE` | `0` | HTTPS'te `1` yap (Render'da otomatik) |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`... |
| `PORT` | `5001` (yerel) / `8000` (Docker) | Dinlenecek port |

## API özeti

| Yöntem | Yol | Yetki | Açıklama |
|---|---|---|---|
| GET | `/health` | herkes | Sağlık, veritabanı, sürüm, çalışma süresi |
| POST | `/api/giris`, `/api/kayit`, `/api/cikis` | – | Giriş, öğrenci kaydı, çıkış |
| GET | `/api/ben`, `/api/veri` | giriş yapmış | Oturum bilgisi, ödev ve ilerleme verisi |
| POST/PUT/DELETE | `/api/odev`, `/api/odev/<id>` | öğretmen | Ödev yönetimi |
| PUT | `/api/ilerleme/<id>` | öğrenci | İlerleme ve teslim kaydı |

## Bulut dağıtımı (Render) ve CD

1. Render panelinde **New → Blueprint** ile bu depoyu seç (`render.yaml` okunur). `DEMO_PASSWORD` sorulunca bir şifre gir.
2. Servis açılınca **Settings → Deploy Hook** adresini kopyala.
3. GitHub deposunda **Settings → Secrets and variables → Actions**:
   - *Secret* `RENDER_DEPLOY_HOOK_URL` = deploy hook adresi
   - *Variable* `APP_URL` = `https://<uygulama-adi>.onrender.com`
4. `main` dalına her push'ta Actions sırasıyla **testleri**, **Docker derlemesini**, **imajı GHCR'ye gönderip Render dağıtımını tetiklemeyi** ve **canlı `/health` doğrulamasını** çalıştırır.

> Not: Render ücretsiz planında dosya sistemi kalıcı değildir. SQLite verisi yeniden başlatmada/dağıtımda sıfırlanır ve örnek veri yeniden yüklenir. Kalıcı veri gerekirse Render Disk veya yönetilen bir veritabanı kullanılmalıdır.

## İzleme ve günlükleme

- `GET /health` → `{"status":"ok","database":"ok","backend":"sqlite","version":"1.0.0","commit":"…","uptime_seconds":123}`. Veritabanı hatasında `503` döner.
- Uygulama günlükleri stdout'a yazılır: istek özeti (yöntem, yol, durum, süre, kullanıcı), girişler, hatalı girişler, ödev/ilerleme değişiklikleri.
- Bulutta: Render panelinde **Logs** sekmesi. Yerelde: `docker compose logs -f app`.

## Güvenlik

Şifreler özetlenerek saklanır (scrypt). Oturum çerezi `HttpOnly` + `SameSite=Lax` (+ HTTPS'te `Secure`). Giriş denemesi sınırı vardır (5 hatalı deneme / 5 dk → 429). Rol bazlı yetkilendirme (403), parametreli SQL ve güvenlik başlıkları (CSP, `X-Frame-Options`, `nosniff`) uygulanır. Docker'da root olmayan kullanıcı kullanılır. Gizli değerler ortam değişkeninden okunur.

## Depo yapısı

```
app.py                 giriş noktası (python app.py / gunicorn app:app)
odevtakip/             Flask uygulaması (routes, db, seed, security, config)
static/index.html      arayüz (tek sayfa)
tests/                 pytest testleri
Dockerfile, docker-compose.yml, render.yaml
.github/workflows/ci.yml   CI/CD
docs/                  mimari, Kanban kartları, Git adımları
scripts/collect_evidence.sh   kanıt toplama
```

Ayrıntılı mimari: [`docs/architecture.md`](docs/architecture.md)
