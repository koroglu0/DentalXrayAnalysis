<div align="center">

# 🦷 Dental X-Ray AI

### Diş röntgenlerinde yapay zeka destekli bulgu tespiti ve klinik akış yönetimi

YOLO ile röntgendeki bulguları saniyeler içinde işaretler, Gemini ile klinik rapor yazar,<br>
doktor, hasta ve yöneticiyi tek bir platformda (web + mobil) buluşturur.

<br>

[![Canlı Demo](https://img.shields.io/badge/🚀_Canlı_Demo-dental--ai--web--beta.vercel.app-0ea5e9?style=for-the-badge)](https://dental-ai-web-beta.vercel.app)

<br>

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white)
![YOLO](https://img.shields.io/badge/Ultralytics-YOLO-111F68?style=flat-square&logo=yolo&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.9_CPU-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)
<br>
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind-3.4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Expo](https://img.shields.io/badge/Expo-54-000020?style=flat-square&logo=expo&logoColor=white)
![React Native](https://img.shields.io/badge/React_Native-0.81-61DAFB?style=flat-square&logo=react&logoColor=black)
<br>
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?style=flat-square&logo=awslambda&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?style=flat-square&logo=amazondynamodb&logoColor=white)
![S3](https://img.shields.io/badge/Amazon_S3-569A31?style=flat-square&logo=amazons3&logoColor=white)
![Cognito](https://img.shields.io/badge/Cognito-DD344C?style=flat-square&logo=amazonaws&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white)

</div>

---

## 📑 İçindekiler

- [✨ Özellikler](#-özellikler)
- [🧠 Yapay Zeka Modeli](#-yapay-zeka-modeli)
- [🏗️ Mimari](#️-mimari)
- [👥 Roller](#-roller)
- [📁 Proje Yapısı](#-proje-yapısı)
- [🚀 Yerelde Çalıştırma](#-yerelde-çalıştırma)
- [☁️ Canlıya Alma](#️-canlıya-alma)
- [📡 API](#-api)
- [🔒 Güvenlik](#-güvenlik)
- [⚠️ Sorumluluk Reddi](#️-sorumluluk-reddi)

---

## ✨ Özellikler

<table>
<tr>
<td width="50%" valign="top">

### 🤖 Yapay Zeka
- **YOLO tabanlı tespit:** röntgendeki bulgular kutucuklarla işaretlenir
- **Güven skoru ve risk seviyesi:** her bulgu için ayrı ayrı
- **Gemini klinik raporu:** özet, risk değerlendirmesi, tedavi planı, takip önerileri
- **PDF rapor:** sonuçları tek tıkla indirme

</td>
<td width="50%" valign="top">

### 🩺 Klinik Akış
- **Hasta → doktor röntgen gönderimi:** bekleyen analizler kuyruğu
- **Doktor geri bildirimi:** hastaya bildirim olarak düşer
- **Randevu sistemi:** müsait saatler, talep ve onay akışı
- **Hasta notları:** doktora özel klinik notlar

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🏥 Organizasyon
- **Klinik / organizasyon yönetimi**
- **Davet koduyla katılım:** kodu yenileme, üyeleri listeleme
- **Yönetici paneli:** kullanıcı istatistikleri, hesap açma/kapama

</td>
<td width="50%" valign="top">

### 🔐 Kimlik ve Platform
- **AWS Cognito:** e-posta doğrulama, şifre sıfırlama
- **Google ile giriş** (Cognito Hosted UI)
- **Web + mobil:** aynı backend, React ve Expo istemcileri
- **Karanlık mod** ve tamamen responsive arayüz

</td>
</tr>
</table>

---

## 🧠 Yapay Zeka Modeli

Model, dental röntgen veri seti üzerinde eğitilmiş bir **Ultralytics YOLO** modelidir (`backend/best_final.pt`, ~22 MB) ve dört sınıf tanır:

| Sınıf | Açıklama |
|:--|:--|
| 🕳️ **Cavity** | Diş çürüğü |
| 🪥 **Fillings** | Dolgu |
| 🦷 **Impacted Tooth** | Gömülü diş |
| 🔩 **Implant** | İmplant |

Analiz akışı:

```mermaid
flowchart LR
    A[📤 Röntgen yükleme] --> B[🧠 YOLO tespiti]
    B --> C[📊 Risk ve güven skorları]
    C --> D[☁️ S3'e kayıt]
    D --> E[✍️ Gemini klinik raporu]
    E --> F[📄 PDF ve geçmiş]
```

---

## 🏗️ Mimari

```mermaid
flowchart TB
    subgraph Clients["🖥️ İstemciler"]
        WEB["⚛️ Web<br/>React + Vite<br/>Vercel"]
        MOB["📱 Mobil<br/>Expo / React Native"]
    end

    subgraph AWS["☁️ AWS · eu-north-1"]
        COG["🔐 Cognito<br/>+ Google IdP"]
        LAMBDA["λ Lambda<br/>Flask + YOLO<br/>container imajı"]
        DDB[("🗄️ DynamoDB<br/>DentalAI_*")]
        S3[("🪣 S3<br/>röntgenler")]
    end

    GEM["✨ Google Gemini"]

    WEB -- giriş --> COG
    MOB -- giriş --> COG
    WEB -- "REST + JWT" --> LAMBDA
    MOB -- "REST + JWT" --> LAMBDA
    LAMBDA --> DDB
    LAMBDA --> S3
    LAMBDA --> GEM
    WEB -. "presigned URL" .-> S3
```

| Katman | Teknoloji | Notlar |
|:--|:--|:--|
| **Backend** | Flask 3 · Ultralytics YOLO · OpenCV · gunicorn | AWS Lambda'da [Lambda Web Adapter](https://github.com/awslabs/aws-lambda-web-adapter) ile, kod değişmeden çalışır |
| **Web** | React 19 · Vite 7 · Tailwind 3.4 · React Router 7 · jsPDF | Vercel'de barınır, `main`'e her push'ta otomatik yayınlanır |
| **Mobil** | Expo 54 · React Native 0.81 · NativeWind | Doktor, hasta ve yönetici ekranları |
| **Veri** | DynamoDB · S3 | Tablolar ilk açılışta otomatik oluşturulur, görseller presigned URL ile sunulur |
| **Kimlik** | Cognito · Google OAuth | Rol bilgisi JWT ile her istekte doğrulanır |
| **Rapor** | Google Gemini | Erişilemezse kural tabanlı yedek rapor üretilir |

> 💸 **Maliyet:** Backend, Lambda'nın ücretsiz kotası içinde çalışır; aylık gider yalnızca imaj depolama (~0,10 $) kadardır. Kullanılmadığında hiç ücret yazmaz.

---

## 👥 Roller

| | 🧑‍⚕️ Doktor | 🙋 Hasta | 🛡️ Yönetici |
|:--|:-:|:-:|:-:|
| Röntgen analizi yapma | ✅ | | |
| Röntgeni doktora gönderme | | ✅ | |
| Bekleyen röntgenleri analiz etme | ✅ | | |
| Geri bildirim ve bildirimler | gönderir | alır | |
| Randevu | onaylar | talep eder | |
| Hasta notları | ✅ | | |
| Organizasyon | katılır | katılır | yönetir |
| Kullanıcı yönetimi | | | ✅ |

---

## 📁 Proje Yapısı

```
Dental_X_ray_AI/
├── 🐍 backend/                 Flask API
│   ├── routes/                 auth · analysis · organization · note · user · feedback · appointment
│   ├── services/               ai (YOLO) · gemini · cognito · s3 · analiz · randevu · not · organizasyon
│   ├── middleware/             JWT / Cognito doğrulama, rol kontrolü
│   ├── config/settings.py      ortam değişkenleri ve ayarlar
│   ├── utils/                  DynamoDB istemcisi, yardımcılar
│   ├── best_final.pt           YOLO model ağırlıkları
│   └── Dockerfile.lambda       Lambda container imajı
├── ⚛️ dental-ai-web/           React web uygulaması
│   └── src/                    pages · components · config
├── 📱 mobile/                  Expo uygulaması
│   └── app/                    (auth) · (doctor) · (patient) · (admin)
└── ☁️ infrastructure/
    ├── setup_aws.py            S3 + Cognito (+ Google) kurulumu
    └── deploy_lambda.py        backend'i Lambda'ya yayınlama
```

---

## 🚀 Yerelde Çalıştırma

**Gereksinimler:** Python 3.10+, Node.js 18+, bir AWS hesabı

<details open>
<summary><b>1️⃣ AWS kaynaklarını kur</b> (bir kez)</summary>

```bash
pip install boto3 python-dotenv
python infrastructure/setup_aws.py --bucket <benzersiz-bucket-adi> --domain-prefix <cognito-on-eki> --frontend-url http://localhost:5173
```

Script; S3 bucket'ını, Cognito kullanıcı havuzunu ve web istemcisini oluşturur, `.env` dosyalarına yazılacak değerleri ekrana basar. Google girişi için `--google` ekleyin.

</details>

<details open>
<summary><b>2️⃣ Backend</b> → <code>http://localhost:5000</code></summary>

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # değerleri doldurun
python app.py
```

</details>

<details open>
<summary><b>3️⃣ Web</b> → <code>http://localhost:5173</code></summary>

```bash
cd dental-ai-web
npm install
cp .env.example .env            # VITE_API_BASE_URL ve VITE_COGNITO_*
npm run dev
```

</details>

<details>
<summary><b>4️⃣ Mobil</b> (opsiyonel)</summary>

```bash
cd mobile
npm install
cp .env.example .env            # EXPO_PUBLIC_API_URL ve EXPO_PUBLIC_COGNITO_*
npm start
```

</details>

<details>
<summary><b>🔑 Ortam değişkenleri</b></summary>

| Dosya | Değişkenler |
|:--|:--|
| `backend/.env` | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `S3_BUCKET_NAME`, `SECRET_KEY`, `FLASK_ENV`, `CORS_ORIGINS`, `USE_COGNITO`, `COGNITO_*`, `GOOGLE_CLIENT_ID/SECRET`, `GEMINI_API_KEY`, `GEMINI_MODELS`, `ADMIN_INVITE_CODE` |
| `dental-ai-web/.env` | `VITE_API_BASE_URL`, `VITE_COGNITO_REGION`, `VITE_COGNITO_CLIENT_ID`, `VITE_COGNITO_DOMAIN` |
| `mobile/.env` | `EXPO_PUBLIC_API_URL`, `EXPO_PUBLIC_COGNITO_DOMAIN`, `EXPO_PUBLIC_COGNITO_CLIENT_ID` |

Ayrıntılar her klasördeki `.env.example` dosyasında. `.env` dosyaları git'e eklenmez.

</details>

---

## ☁️ Canlıya Alma

### Backend → AWS Lambda

```bash
python infrastructure/deploy_lambda.py --profile <aws-profili> \
    --cors-origin https://<frontend-adresi> \
    --budget-email <eposta>
```

Tek komutla: Docker imajını derler ve ECR'a yükler → IAM yürütme rolünü oluşturur → Lambda fonksiyonunu ve herkese açık Function URL'i kurar → log saklama süresini ve aylık bütçe alarmını ayarlar. Tekrar çalıştırmak güvenlidir; mevcut kaynakları günceller.

> Lambda'da AWS anahtarı tutulmaz; erişim yürütme rolüyle sağlanır.

### Web → Vercel

`main` dalına push yapıldığında Vercel otomatik yayınlar. Elle yayınlamak için repo kökünden:

```bash
vercel deploy --prod
```

Vercel'de `VITE_API_BASE_URL` (Lambda adresi) ve `VITE_COGNITO_*` değişkenlerini tanımlamayı unutmayın.

---

## 📡 API

Tüm uçlar `/api` ön ekiyle sunulur ve `Authorization: Bearer <token>` bekler (giriş/kayıt uçları hariç).

<details>
<summary><b>🔐 Kimlik doğrulama</b></summary>

| Metot | Uç | Açıklama |
|:--|:--|:--|
| `POST` | `/register` | Kayıt (doktor / hasta) |
| `POST` | `/login` | Giriş, token döner |
| `POST` | `/confirm-email` | E-posta doğrulama |
| `POST` | `/forgot-password` · `/reset-password` | Şifre sıfırlama |
| `POST` | `/refresh-token` | Token yenileme |
| `POST` | `/cognito-callback` | Google (Hosted UI) dönüşü |
| `POST` | `/complete-google-profile` | Google ile ilk girişte rol seçimi |
| `GET` | `/me` | Oturumdaki kullanıcı |

</details>

<details>
<summary><b>🧠 Analiz</b></summary>

| Metot | Uç | Açıklama |
|:--|:--|:--|
| `POST` | `/analyze` | Röntgen yükle ve YOLO ile analiz et |
| `POST` | `/analyze-pending` | Hastanın gönderdiği röntgeni analiz et |
| `POST` | `/patient/send-xray` | Hasta röntgeni doktora gönderir |
| `GET` | `/doctor/pending-xrays` | Bekleyen röntgenler |
| `GET` | `/history` | Analiz geçmişi |
| `GET` · `DELETE` | `/analysis/<id>` | Tek analiz |
| `GET` | `/analysis/image-url` | Görsel için presigned URL |
| `POST` | `/generate-report` | Gemini klinik raporu |

</details>

<details>
<summary><b>🩺 Klinik akış</b></summary>

| Metot | Uç | Açıklama |
|:--|:--|:--|
| `POST` | `/feedbacks` | Doktordan hastaya geri bildirim |
| `GET` | `/feedbacks/mine` · `/feedbacks/unread-count` | Hastanın bildirimleri |
| `PUT` | `/feedbacks/<id>/read` | Okundu işaretle |
| `GET` | `/appointments/slots` | Müsait saatler |
| `POST` | `/appointments` | Randevu talebi |
| `GET` | `/appointments/mine` · `/appointments/doctor` | Randevular |
| `PUT` | `/appointments/<id>` | Randevu durumunu güncelle |
| `POST` · `GET` · `PUT` · `DELETE` | `/notes`, `/notes/<id>` | Hasta notları |
| `GET` | `/notes/doctor` · `/notes/patient/<id>` | Notları listele |

</details>

<details>
<summary><b>🏥 Organizasyon ve yönetim</b></summary>

| Metot | Uç | Açıklama |
|:--|:--|:--|
| `GET` · `POST` | `/organizations` | Listele / oluştur |
| `GET` · `PUT` · `DELETE` | `/organizations/<id>` | Organizasyon detayı |
| `POST` | `/organizations/join` · `/organizations/<id>/leave` | Katıl / ayrıl |
| `GET` | `/organizations/<id>/members` | Üyeler |
| `GET` · `POST` | `/organizations/<id>/invite-code[/regenerate]` | Davet kodu |
| `GET` | `/users` · `/users/stats` | Kullanıcılar ve istatistikler |
| `GET` · `PUT` · `DELETE` | `/users/<id>` | Kullanıcı yönetimi |
| `POST` | `/users/<id>/toggle-status` | Hesabı aç / kapat |
| `GET` | `/health` | Sağlık kontrolü |

</details>

---

## 🔒 Güvenlik

- 🔑 Kimlik doğrulama AWS Cognito ile; şifreler uygulamada saklanmaz
- 🛂 Rol bazlı yetki: her uç, JWT'deki role göre korunur
- 🙈 Hastalar yalnızca kendi röntgen ve analizlerine erişebilir
- 🪣 S3 bucket'ı herkese kapalıdır; görseller süreli presigned URL ile açılır
- 🌐 CORS yalnızca tanımlı frontend adreslerine izin verir
- 🧾 Canlıda `SECRET_KEY` zorunludur; Lambda'da AWS anahtarı tutulmaz
- 📏 Yalnızca JPG / PNG kabul edilir

---

## ⚠️ Sorumluluk Reddi

> Bu proje bir **bitirme projesi** olarak eğitim ve araştırma amacıyla geliştirilmiştir.
> Yapay zeka çıktıları **klinik tanı yerine geçmez**; kesin tanı ve tedavi için mutlaka bir diş hekimine başvurulmalıdır.

---

<div align="center">

### 👨‍💻 Geliştirici

**Mert Köroğlu** · [@koroglu0](https://github.com/koroglu0)

<sub>Teşekkürler: <a href="https://github.com/ultralytics/ultralytics">Ultralytics YOLO</a> · <a href="https://react.dev/">React</a> · <a href="https://flask.palletsprojects.com/">Flask</a> · <a href="https://tailwindcss.com/">Tailwind CSS</a> · <a href="https://expo.dev/">Expo</a> · <a href="https://ai.google.dev/">Google Gemini</a></sub>

<br>

⭐ Projeyi beğendiyseniz yıldız bırakmayı unutmayın!

</div>
