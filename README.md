# TEMSA Saha Şikâyetleri Analiz ve Karar Destek Sistemi

Python, SQLite, 8D, Balık Kılçığı, TRIZ ve Power BI kullanılarak geliştirilen; saha şikâyetlerinin kaydedilmesini, analiz edilmesini, kök nedenlerinin değerlendirilmesini, çözüm önerilerinin önceliklendirilmesini ve 8D süreci boyunca takip edilmesini sağlayan bütünleşik karar destek projesi.

\---

## İçindekiler

1. [Proje Hakkında](#proje-hakkında)
2. [Önemli Veri Uyarısı](#önemli-veri-uyarısı)
3. [Projenin Amacı](#projenin-amacı)
4. [Temel Özellikler](#temel-özellikler)
5. [Kullanılan Teknolojiler](#kullanılan-teknolojiler)
6. [Sistem Mimarisi](#sistem-mimarisi)
7. [Veri Modeli](#veri-modeli)
8. [Şikâyet ve 8D Süreç Mantığı](#şikâyet-ve-8d-süreç-mantığı)
9. [Kök Neden, Balık Kılçığı ve TRIZ Entegrasyonu](#kök-neden-balık-kılçığı-ve-triz-entegrasyonu)
10. [Çözüm Öneri ve Önceliklendirme Modeli](#çözüm-öneri-ve-önceliklendirme-modeli)
11. [Power BI Raporu](#power-bi-raporu)
12. [Proje Klasör Yapısı](#proje-klasör-yapısı)
13. [Kurulum](#kurulum)
14. [Çalıştırma Sırası](#çalıştırma-sırası)
15. [Üretilen Çıktılar](#üretilen-çıktılar)
16. [Veri Kalitesi ve Doğrulama](#veri-kalitesi-ve-doğrulama)
17. [Mevcut Veri Seti Özeti](#mevcut-veri-seti-özeti)
18. [Sınırlamalar](#sınırlamalar)
19. [Geliştirme Fikirleri](#geliştirme-fikirleri)

\---

## Proje Hakkında

Bu proje, saha mühendisliği süreçlerinde karşılaşılan müşteri ve servis şikâyetlerini yalnızca sayısal olarak raporlamak yerine, şikâyetin ilk kaydından vaka kapanışına kadar izlenebilir bir problem çözme yapısına dönüştürmek amacıyla geliştirilmiştir.

Sistem; araç modeli, araç tipi, şikâyet kategorisi, arıza türü, önem seviyesi, şikâyet durumu, güvenlik etkisi, müşteri etkisi, kök neden, çözüm, aksiyon, doğrulama ve tekrar önleme bilgilerini ilişkisel bir SQLite veritabanında bir araya getirir.

Proje üç ana katmandan oluşur:

|Katman|Açıklama|
|-|-|
|Veri katmanı|SQLite üzerinde ilişkisel veritabanı, yabancı anahtarlar, kontrol kısıtları ve süreç tabloları|
|Analiz ve karar destek katmanı|Python, SQL, pandas ve kural tabanlı puanlama yöntemleri|
|Raporlama katmanı|CSV veri çıkışları ve çok sayfalı Power BI raporu|

Sistemin temel yaklaşımı şöyledir:

```text
Sentetik şikâyet verisi
        ↓
SQLite ilişkisel veritabanı
        ↓
Python ve SQL analizleri
        ↓
Kök neden ve çözüm değerlendirmesi
        ↓
8D + Balık Kılçığı + TRIZ süreci
        ↓
Aksiyon, doğrulama ve kapanış
        ↓
Power BI karar destek raporu
```

\---

## Önemli Veri Uyarısı

> \\\\\\\*\\\\\\\*Bu projede gerçek TEMSA saha şikâyetleri veya gerçek müşteri verileri kullanılmamaktadır.\\\\\\\*\\\\\\\*

Araç model adları anonimleştirilmiştir. Şikâyet kayıtları, arıza dağılımları, açıklamalar, tarihler, önem seviyeleri, kök nedenler, güven puanları, çözüm etkililik puanları, tekrar bilgileri ve diğer süreç değerleri proje amacıyla kontrollü biçimde oluşturulmuş sentetik verilerdir.

Bu nedenle Power BI raporundaki sonuçlar:

* TEMSA’nın gerçek saha performansını,
* gerçek arıza oranlarını,
* gerçek müşteri memnuniyetini,
* gerçek güvenlik performansını,
* gerçek çözüm sürelerini

ifade etmez.

Proje çıktıları, geliştirilen veri modeli ile analiz ve karar destek yöntemlerinin nasıl çalıştığını göstermek amacıyla kullanılmalıdır.

README, sunum veya raporlarda kullanılabilecek uygun ifade:

> Bu projedeki analizler kontrollü olarak oluşturulan sentetik veri setine dayanmaktadır ve gerçek TEMSA saha verilerini temsil etmemektedir.

\---

## Projenin Amacı

Projenin ana amacı, saha şikâyetlerini dağınık kayıtlar hâlinde tutmak yerine veri tabanı temelli, analiz edilebilir ve karar desteği üretebilir bir sisteme dönüştürmektir.

Sistem aşağıdaki sorulara cevap vermeyi hedefler:

* Hangi araç modellerinde ve kategorilerde daha fazla şikâyet oluşmaktadır?
* Hangi arıza türleri güvenlik ve müşteri etkisi bakımından daha kritiktir?
* Hangi şikâyetler çözülmüş, hangileri inceleme veya doğrulama sürecindedir?
* Şikâyetlerin muhtemel ve doğrulanmış kök nedenleri nelerdir?
* Hangi çözümler daha yüksek güven ve etkililik değerine sahiptir?
* Hangi şikâyetlere önce müdahale edilmelidir?
* Her vaka 8D metodolojisinin hangi aşamasındadır?
* Kalıcı aksiyon doğrulanmış mıdır?
* Problemin tekrarını önlemek için hangi sistematik önlem tanımlanmıştır?
* TRIZ çelişki matrisi hangi yaratıcı problem çözme prensiplerini önermektedir?

\---

## Temel Özellikler

### Şikâyet yönetimi

Sistem; şikâyet tarihi, çözüm tarihi, son güncelleme tarihi, araç modeli, kategori, arıza türü, şikâyet açıklaması, önem seviyesi, durum ve şikâyet kaynağı bilgilerini saklar.

### Arıza türü ve etki analizi

Her arıza türü için 1–5 aralığında güvenlik ve müşteri etki puanı bulunur. Bu iki değer, arıza türünün birleşik etkisini hesaplamak için kullanılır.

### Kök neden analizi

Her şikâyet bir veya daha fazla muhtemel kök nedenle ilişkilendirilebilir. Bu ilişkide 0–1 aralığında bir güven puanı tutulur.

### Çözüm öneri sistemi

Kök nedenler, uygulanabilir çözümler ve bu çözümlerin etkililik puanlarıyla ilişkilendirilir. Sistem her şikâyet için en yüksek puanlı çözümü seçer ve tüm şikâyetleri karar önceliğine göre sıralar.

### 8D süreç takibi

Her şikâyet için bir 8D vakası açılır. Her vaka D1–D8 adımlarının tamamını içerir; ulaşılan adımlar tamamlanmış veya devam ediyor, henüz ulaşılmayan adımlar ise başlanmadı olarak tutulur.

### Balık Kılçığı sınıflandırması

D4 kök neden analizinde kök nedenler Balık Kılçığı dallarıyla sınıflandırılır. Mevcut veri setinde **Makine, Metot, Malzeme ve Ölçüm** dalları kullanılmaktadır.

### TRIZ çelişki analizi

Doğrulanan kök nedenler için teknik çelişkiler oluşturulur, klasik 39 mühendislik parametresi üzerinden 40 TRIZ prensibi değerlendirilir ve her çelişki için birincil, destekleyici ve aday yaklaşımlar üretilir.

### Aksiyon zinciri

Sistem aşağıdaki aksiyon zincirini izler:

```text
D3 Geçici Aksiyon
        ↓
D4 Kök Neden Doğrulama
        ↓
TRIZ Teknik Çelişki Analizi
        ↓
D5 Kalıcı Düzeltici Aksiyon
        ↓
D6 Etkinlik Doğrulaması
        ↓
D7 Önleyici Aksiyon
        ↓
D8 Vaka Kapanışı
```

### Power BI raporlama

Şikâyet, arıza türü, kök neden, çözüm, 8D adımı, aksiyon, değerlendirme ve TRIZ sonuçları ayrı veri tabloları hâlinde Power BI’a aktarılır.

\---

## Kullanılan Teknolojiler

|Teknoloji|Kullanım amacı|
|-|-|
|Python|Veri üretimi, süreç otomasyonu, analiz, doğrulama ve dışa aktarma|
|SQLite|İlişkisel veritabanı ve veri bütünlüğü|
|SQL|Tablo birleştirme, filtreleme, özetleme ve süreç kontrolleri|
|pandas|Veri hazırlama, hesaplama, sıralama ve CSV üretimi|
|matplotlib|Analiz grafiklerinin oluşturulması|
|Power BI Desktop|Etkileşimli raporlama ve karar destek panelleri|
|DB Browser for SQLite|Veritabanını görsel olarak inceleme ve sorgulama|
|TRIZ|Teknik çelişki analizi ve yaratıcı çözüm yönlerinin üretilmesi|
|8D|Disiplinli problem çözme ve aksiyon takibi|
|Balık Kılçığı|Kök nedenlerin sistematik sınıflandırılması|

Python tarafında temel haricî bağımlılıklar:

```text
pandas
matplotlib
```

`sqlite3`, `pathlib`, `datetime`, `random` ve `csv` Python standart kütüphanesinden kullanılır.

\---

## Sistem Mimarisi

### 1\. Veri üretim katmanı

Sentetik veri üretim kuralları şu unsurları birlikte değerlendirir:

* araç ve araç tipi,
* şikâyet kategorisi,
* kategoriye uygun arıza türü,
* arıza türüne uygun şikâyet açıklaması,
* arıza türüne uygun kök nedenler,
* kök nedene uygun çözüm adayları,
* önem seviyesi,
* şikâyetin yaşı,
* süreç durumu,
* çözüm ve son güncelleme tarihleri.

Rastgele üretim tamamen başıboş değildir. Ağırlık tabloları ve doğrulama fonksiyonları sayesinde kategori–arıza türü, arıza türü–kök neden ve kök neden–çözüm ilişkileri mantıksal olarak sınırlandırılır.

### 2\. Veritabanı katmanı

Veriler SQLite üzerinde normalleştirilmiş tablolarda tutulur. Yabancı anahtarlar ve `CHECK` kısıtları sayesinde aşağıdaki türde hatalar engellenir:

* olmayan modele şikâyet bağlanması,
* kategoriyle uyumsuz arıza türü kullanılması,
* aynı ilişkinin tekrar eklenmesi,
* geçersiz 8D kodu veya durum değeri,
* 1–5 aralığı dışındaki değerlendirme puanları,
* tamamlanma tarihinin başlangıç tarihinden önce olması,
* D8’e gelmeden vakanın kapatılması.

### 3\. Analiz katmanı

Python ve SQL ile şu analizler gerçekleştirilir:

* kategori, model, durum ve önem dağılımı,
* aylık şikâyet eğilimi,
* arıza türü etki analizi,
* kök neden Pareto analizi,
* ağırlıklı kök neden önceliği,
* çözüm öneri puanı,
* karar öncelik sırası,
* çözüm türü ve çözüm sıklığı analizi,
* çözüm süresi ve son güncellemeden geçen süre,
* 8D aşama ve adım süresi analizi,
* aksiyon ve doğrulama durumu,
* TRIZ çelişki ve portföy analizi.

### 4\. Raporlama katmanı

Analiz sonuçları UTF-8 BOM biçiminde CSV dosyalarına aktarılır. Bu dosyalar Power BI veri modeli tarafından kullanılır.

\---

## Veri Modeli

### Temel şikâyet tabloları

|Tablo|Görevi|
|-|-|
|`system\\\\\\\_parameters`|Referans tarihi gibi merkezi sistem parametreleri|
|`vehicle\\\\\\\_models`|Araç modeli ve araç tipi bilgileri|
|`complaint\\\\\\\_categories`|Şikâyet kategorileri|
|`failure\\\\\\\_modes`|Kategoriye bağlı gözlenen arıza türleri ve etki puanları|
|`complaints`|Ana saha şikâyeti kayıtları|
|`root\\\\\\\_causes`|Kök neden kataloğu|
|`solutions`|Çözüm kataloğu|
|`complaint\\\\\\\_root\\\\\\\_causes`|Şikâyet–kök neden ilişkisi ve güven puanı|
|`root\\\\\\\_cause\\\\\\\_solutions`|Kök neden–çözüm ilişkisi ve etkililik puanı|

### 8D tabloları

|Tablo|Görevi|
|-|-|
|`eight\\\\\\\_d\\\\\\\_cases`|Her şikâyete ait 8D vakası, mevcut aşama ve kapanış bilgisi|
|`eight\\\\\\\_d\\\\\\\_steps`|Her vaka için D1–D8 adımları, durumlar ve tarihler|
|`eight\\\\\\\_d\\\\\\\_team\\\\\\\_members`|Vaka ekibi, departman, rol ve takım lideri bilgisi|
|`eight\\\\\\\_d\\\\\\\_assessments`|Marka, güvenlik, VOR, teslimat, satış, maliyet, kalite, sıklık ve tekrar değerlendirmeleri|
|`eight\\\\\\\_d\\\\\\\_actions`|D3, D5, D6 ve D7 aksiyonları|
|`eight\\\\\\\_d\\\\\\\_root\\\\\\\_cause\\\\\\\_analysis`|D4 kök neden analizi, Balık Kılçığı dalı ve doğrulama sonucu|

### TRIZ tabloları

|Tablo|Görevi|
|-|-|
|`triz\\\\\\\_principles`|40 TRIZ prensibi|
|`triz\\\\\\\_engineering\\\\\\\_parameters`|Klasik 39 mühendislik parametresi|
|`triz\\\\\\\_contradiction\\\\\\\_matrix\\\\\\\_cells`|39 × 39 çelişki matrisi hücreleri|
|`triz\\\\\\\_contradiction\\\\\\\_matrix\\\\\\\_principles`|Matris hücreleri ile önerilen prensiplerin ilişkisi|
|`eight\\\\\\\_d\\\\\\\_triz\\\\\\\_analysis`|Vaka, kök neden ve çelişki seviyesinde TRIZ değerlendirmesi|
|`eight\\\\\\\_d\\\\\\\_triz\\\\\\\_case\\\\\\\_portfolio`|Vaka seviyesinde birleştirilmiş TRIZ prensip portföyü|

\---

## Şikâyet ve 8D Süreç Mantığı

Projede şikâyet durum sırası sabittir:

```text
1. Doğrulama Bekliyor
2. İnceleniyor
3. Çözüldü
```

Bu sıra, 8D aşamalarına aşağıdaki şekilde bağlanır:

|Şikâyet durumu|Uygun 8D aralığı|Vaka durumu|
|-|-|-|
|Doğrulama Bekliyor|D1–D3|Devam Ediyor|
|İnceleniyor|D4–D7|Devam Ediyor|
|Çözüldü|D8|Kapatıldı|

Açık vakalarda mevcut aşamadan önceki adımlar tamamlanmış, mevcut adım devam ediyor ve sonraki adımlar başlanmadı olarak tutulur. Kapalı D8 vakalarında sekiz adımın tamamı tamamlanmıştır.

### D1 – Ekip oluşturma

Kategoriye göre bir Saha Mühendisliği uzmanı vaka lideri olarak atanır. İlgili teknik bölüm ekibe eklenir. Orta ve yüksek önem seviyelerinde Kalite; yüksek önem seviyesinde ayrıca Servis desteği eklenir.

### D2 – Problemi tanımlama

Şikâyet açıklaması, araç, kategori, arıza türü, önem seviyesi ve etki bilgileri kullanılarak problem ifadesi oluşturulur.

### D3 – Geçici aksiyon

Problemin etkisini sınırlamak amacıyla kategoriye ve arıza davranışına uygun geçici saha aksiyonu tanımlanır.

### D4 – Kök neden analizi

Olası kök nedenler Balık Kılçığı dalları altında değerlendirilir. Kök nedenler doğrulanır, elenir veya doğrulanıyor durumunda tutulur. Doğrulanan birincil kök neden sonraki aşamaların temelini oluşturur.

### D5 – Kalıcı düzeltici aksiyon

Doğrulanmış birincil kök neden için çözüm adayları değerlendirilir. En uygun çözüm seçilir ve TRIZ tarafından üretilen teknik çözüm yönleri aksiyon açıklamasına rehberlik eder.

### D6 – Uygulama ve etkinlik doğrulaması

Kalıcı çözüm için çözüm türüne uygun doğrulama yöntemi ve kabul kriteri oluşturulur. Tamamlanan D6 kayıtları başarılı olarak işaretlenir; devam eden doğrulamalar bekliyor durumunda tutulur.

### D7 – Tekrarı önleme

D5 yalnızca mevcut vakayı çözmeye odaklanırken D7 aynı kök nedenin benzer araçlarda veya gelecekte yeniden oluşmasını azaltacak sistematik önlemleri tanımlar. Bunlar bakım planı, kontrol planı, kalibrasyon standardı, montaj standardı, yazılım sürüm yönetimi ve izleme adımlarını içerebilir.

### D8 – Kapanış

Bir vaka yalnızca aşağıdaki koşullar sağlandığında kapatılır:

1. Birincil kök neden doğrulanmıştır.
2. Kalıcı düzeltici aksiyon tamamlanmıştır.
3. D6 doğrulaması başarılıdır.
4. D7 önleyici aksiyonu tamamlanmıştır.
5. D8 adımı tamamlanmıştır.

Kapanış sırasında vaka özeti ve ekip katkı notu oluşturulur.

\---

## Kök Neden, Balık Kılçığı ve TRIZ Entegrasyonu

### Balık Kılçığı analizi

D4 aşamasındaki olası kök nedenler yalnızca isim olarak saklanmaz; her biri bir Balık Kılçığı dalıyla eşleştirilir. Böylece Power BI üzerinde kök nedenlerin hangi sistematik başlıklarda yoğunlaştığı görülebilir.

Mevcut veri setindeki dallar:

* Makine
* Metot
* Malzeme
* Ölçüm

### TRIZ bilgi tabanı

TRIZ modülü aşağıdaki bilgi kaynaklarını kullanır:

* 40 yaratıcı problem çözme prensibi,
* 39 klasik mühendislik parametresi,
* 39 × 39 Altshuller çelişki matrisi,
* arıza türüne göre teknik çelişki bağlamları,
* kök nedene ve neden türüne göre proje özelinde mühendislik değerlendirmeleri.

### Çelişki seviyesinde değerlendirme

Her teknik çelişkide iyileştirilmek istenen parametre ile kötüleşebilecek parametre belirlenir. Matrisin önerdiği prensipler aşağıdaki bileşenlerle değerlendirilir:

```text
TRIZ relevance\\\\\\\_score =
    matrix\\\\\\\_support\\\\\\\_score × 0.20
  + (contradiction\\\\\\\_fit / 5) × 0.25
  + (root\\\\\\\_cause\\\\\\\_fit / 5) × 0.25
  + (solution\\\\\\\_compatibility / 5) × 0.15
  + (recurrence\\\\\\\_prevention / 5) × 0.15
```

Bu puan **klasik TRIZ metodolojisinin standart bir puanı değildir**. Proje kapsamında, matris önerilerini açıklanabilir ve sıralanabilir hâle getirmek için geliştirilmiş yardımcı bir değerlendirmedir.

Her çelişki için:

* bir adet `PRIMARY`,
* en fazla iki adet `SUPPORTING`,
* kalanlar `CANDIDATE`

olarak sınıflandırılır.

### Vaka seviyesinde TRIZ portföyü

Aynı prensip farklı teknik çelişkilerde tekrar önerilebileceği için ikinci bir portföy katmanı oluşturulur. Bu katman; bir prensibin kaç çelişkiyi desteklediğini, kaç kez birincil veya destekleyici seçildiğini ve ortalama uygunluğunu bir araya getirir.

Vaka seviyesinde prensipler:

* `CASE\\\\\\\_PRIMARY`,
* `CASE\\\\\\\_SUPPORTING`,
* `CASE\\\\\\\_CANDIDATE`

olarak sınıflandırılır.

TRIZ, mevcut çözüm kataloğunun yerine geçmez. Teknik çözüm yönü sağlar ve D5 kalıcı aksiyon açıklamasını zenginleştirir.

\---

## Çözüm Öneri ve Önceliklendirme Modeli

### Birleşik etki puanı

Arıza türünün güvenlik ve müşteri etkisi aşağıdaki formülle birleştirilir:

```text
combined\\\\\\\_impact\\\\\\\_score =
    safety\\\\\\\_impact\\\\\\\_score × 0.70
  + customer\\\\\\\_impact\\\\\\\_score × 0.30
```

Güvenlik etkisine daha yüksek ağırlık verilmiştir.

### Çözüm öneri puanı

Bir çözümün belirli bir şikâyet için uygunluğu:

```text
recommendation\\\\\\\_score =
    confidence\\\\\\\_score × effectiveness\\\\\\\_score
```

* `confidence\\\\\\\_score`: Şikâyet ile kök neden arasındaki ilişkinin güveni
* `effectiveness\\\\\\\_score`: Kök neden ile çözüm arasındaki ilişkinin etkililiği

Her şikâyet için en yüksek öneri puanına sahip çözüm seçilir.

### Karar öncelik puanı

Çözümün uygunluğu ile arıza türünün etkisi birleştirilir:

```text
decision\\\\\\\_priority\\\\\\\_score =
    recommendation\\\\\\\_score × combined\\\\\\\_impact\\\\\\\_score
```

Bu değer, çözüm önerisi güçlü ve etkisi yüksek şikâyetlerin daha üst sırada değerlendirilmesini sağlar.

Eşitlik durumunda etkililik puanı, güven puanı ve çözüm adı gibi deterministik bağlayıcılar kullanılır.

> TRIZ uygunluk puanı çözüm öneri formülüne doğrudan eklenmez. TRIZ, D5 aşamasında teknik çözüm yönü ve açıklanabilir mühendislik rehberi olarak kullanılır.

\---

## Power BI Raporu

Power BI raporu, ana şikâyet analizi ile 8D–TRIZ sürecini aynı raporda birleştirir.

Mevcut rapor sayfaları:

|Sayfa|İçerik|
|-|-|
|Yönetici Özeti|Temel KPI’lar ve genel sistem görünümü|
|Şikayet Analizi|Durum, önem ve zaman bazlı şikâyet analizi|
|Araç Ve Kategori Analizi|Araç modeli, araç tipi ve kategori dağılımları|
|Arıza Türü Ve Etki Analizi|Güvenlik, müşteri etkisi ve birleşik etki analizi|
|Çözüm Karar Destek Analizi|Öneri puanı, karar önceliği ve çözüm sıralaması|
|8D Genel Görünüm|Vaka durumu, mevcut disiplin ve değerlendirme görünümü|
|8D Adım Performansı|D1–D8 adımlarının durum ve süre analizi|
|8D Aksiyonlar ve Doğrulama|D3, D5, D6 ve D7 aksiyonları|
|Kök Neden ve Balık Kılçığı|D4 kök neden dağılımı ve doğrulama sonuçları|
|TRIZ Çelişki Matrisi|İyileşen ve kötüleşen parametre eşleşmeleri|
|TRIZ Teknik Çelişki Analizi|Çelişki seviyesinde prensip değerlendirmeleri|
|TRIZ Prensip Değerlendirmesi|Birincil, destekleyici ve aday prensipler|
|Vaka Portföyü|Vaka seviyesinde TRIZ prensip portföyü|

Power BI veri modeli şu ana CSV gruplarını kullanır:

* şikâyet ana tablosu,
* 8D vakaları,
* 8D adımları,
* 8D aksiyonları,
* D4 kök neden analizi,
* TRIZ çelişki analizi,
* TRIZ vaka portföyü.

\---

## Proje Klasör Yapısı

Aşağıdaki yapı sürüm numarası veya parantezli indirme ekleri kaldırılmış, düzenli depo yapısını göstermektedir:

```text
TEMSA\\\\\\\_FIELD\\\\\\\_PROJECT/
│
├── database/
│   └── field\\\\\\\_complaints.db
│
├── outputs/
│   ├── graphs/
│   ├── complaints\\\\\\\_for\\\\\\\_analysis.csv
│   ├── priority\\\\\\\_solution\\\\\\\_recommendations.csv
│   ├── powerbi\\\\\\\_main\\\\\\\_table.csv
│   ├── powerbi\\\\\\\_8d\\\\\\\_cases.csv
│   ├── powerbi\\\\\\\_8d\\\\\\\_steps.csv
│   ├── powerbi\\\\\\\_8d\\\\\\\_actions.csv
│   ├── powerbi\\\\\\\_8d\\\\\\\_root\\\\\\\_cause\\\\\\\_analysis.csv
│   ├── powerbi\\\\\\\_triz\\\\\\\_analysis.csv
│   └── powerbi\\\\\\\_triz\\\\\\\_case\\\\\\\_portfolio.csv
│
├── src/
│   ├── project\\\\\\\_config.py
│   ├── database\\\\\\\_setup.py
│   ├── 1\\\\\\\_insert\\\\\\\_sample\\\\\\\_data.py
│   ├── 2\\\\\\\_insert\\\\\\\_8d\\\\\\\_sample\\\\\\\_data.py
│   ├── 3\\\\\\\_insert\\\\\\\_8d\\\\\\\_steps.py
│   ├── 4\\\\\\\_insert\\\\\\\_8d\\\\\\\_team\\\\\\\_data.py
│   ├── \\\\\\\[8D assessment, D3 ve D4 veri üretim dosyaları]
│   ├── 8\\\\\\\_insert\\\\\\\_triz\\\\\\\_analysis.py
│   ├── 9\\\\\\\_insert\\\\\\\_d5\\\\\\\_action\\\\\\\_data.py
│   ├── 10\\\\\\\_insert\\\\\\\_d6\\\\\\\_verification\\\\\\\_data.py
│   ├── 11\\\\\\\_insert\\\\\\\_d7\\\\\\\_preventive\\\\\\\_action\\\\\\\_data.py
│   ├── 12\\\\\\\_insert\\\\\\\_d8\\\\\\\_closure\\\\\\\_data.py
│   ├── 13\\\\\\\_final\\\\\\\_database\\\\\\\_validation.py
│   ├── triz\\\\\\\_knowledge\\\\\\\_base.py
│   ├── triz\\\\\\\_contradiction\\\\\\\_matrix.csv
│   ├── python\\\\\\\_analysis.py
│   ├── solution\\\\\\\_recommendation.py
│   ├── powerbi\\\\\\\_export.py
│   └── powerbi\\\\\\\_8d\\\\\\\_export.py
│
├── TemsaFieldComplaintsDashboard.pbix
├── requirements.txt
└── README.md
```

\---

## Kurulum

### Gereksinimler

* Python 3.x
* Power BI Desktop
* İsteğe bağlı olarak DB Browser for SQLite

### Depoyu klonlama

```bash
git clone <repository-url>
cd TEMSA\\\\\\\_FIELD\\\\\\\_PROJECT
```

### Sanal ortam oluşturma

Windows:

```bash
python -m venv .venv
.venv\\\\\\\\Scripts\\\\\\\\activate
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Bağımlılıkları yükleme

```bash
pip install pandas matplotlib
```

Bir `requirements.txt` dosyası oluşturulursa:

```bash
pip install -r requirements.txt
```

### Proje ayarları

`project\\\\\\\_config.py` içinde en az şu parametrelerin tanımlı olması gerekir:

```python
RANDOM\\\\\\\_SEED
DATA\\\\\\\_START\\\\\\\_DATE
DATA\\\\\\\_END\\\\\\\_DATE
REFERENCE\\\\\\\_DATE
```

`REFERENCE\\\\\\\_DATE`, sentetik süreç yaşı, açık vaka süreleri, 8D ilerlemesi ve Power BI zaman hesaplamaları için merkezi referans tarihidir. Mevcut veritabanı anlık görüntüsünde sistem referans tarihi **2026-06-30** olarak kayıtlıdır.

\---

## Çalıştırma Sırası

Dosyalar birbirine bağlı olduğu için sıra önemlidir. Eski ustaların dediği gibi: temel sağlam değilse çatı Power BI olsa da eğri durur.

### 1\. Veritabanı şemasını oluşturma

```bash
python src/database\\\\\\\_setup.py
```

### 2\. Temel sentetik veriyi üretme

```bash
python src/1\\\\\\\_insert\\\\\\\_sample\\\\\\\_data.py
```

Bu aşama araç modelleri, kategoriler, arıza türleri, şikâyetler, kök nedenler, çözümler ve ilişki tablolarını oluşturur.

### 3\. 8D vakalarını oluşturma

```bash
python src/2\\\\\\\_insert\\\\\\\_8d\\\\\\\_sample\\\\\\\_data.py
```

Her şikâyet için bir 8D vakası açılır ve şikâyet durumu, yaş ve önem seviyesine göre mevcut disiplin belirlenir.

### 4\. D1–D8 adımlarını oluşturma

```bash
python src/3\\\\\\\_insert\\\\\\\_8d\\\\\\\_steps.py
```

Her vaka için sekiz adım oluşturulur. Mevcut adımdan önceki adımlar tamamlandı, mevcut adım devam ediyor, sonraki adımlar başlanmadı olarak işaretlenir.

### 5\. 8D ekiplerini oluşturma

```bash
python src/4\\\\\\\_insert\\\\\\\_8d\\\\\\\_team\\\\\\\_data.py
```

Kategoriye ve önem seviyesine göre vaka lideri, teknik ekip, Kalite ve Servis rolleri atanır.

### 6\. Değerlendirme, D3 ve D4 verilerini oluşturma

Bu aşamada vaka etki değerlendirmeleri, geçici aksiyonlar ve kök neden doğrulama kayıtları üretilir. İlgili dosyalar proje deposundaki sıra numaralarına göre çalıştırılmalıdır.

### 7\. TRIZ analizini oluşturma

```bash
python src/8\\\\\\\_insert\\\\\\\_triz\\\\\\\_analysis.py
```

TRIZ tabloları, klasik çelişki matrisi, çelişki seviyesi değerlendirmeleri ve vaka portföyü yeniden oluşturulur.

### 8\. D5 kalıcı aksiyonlarını oluşturma

```bash
python src/9\\\\\\\_insert\\\\\\\_d5\\\\\\\_action\\\\\\\_data.py
```

Doğrulanmış kök neden, çözüm öneri puanı ve seçilmiş TRIZ yaklaşımları kullanılarak kalıcı düzeltici aksiyon oluşturulur.

### 9\. D6 doğrulama kayıtlarını oluşturma

```bash
python src/10\\\\\\\_insert\\\\\\\_d6\\\\\\\_verification\\\\\\\_data.py
```

Çözüm türüne uygun doğrulama yöntemi ve kabul kriteri oluşturulur.

### 10\. D7 önleyici aksiyonlarını oluşturma

```bash
python src/11\\\\\\\_insert\\\\\\\_d7\\\\\\\_preventive\\\\\\\_action\\\\\\\_data.py
```

Kök nedenin tekrarını azaltacak bakım, kontrol, kalibrasyon, montaj veya yazılım standardı tanımlanır.

### 11\. D8 kapanışlarını oluşturma

```bash
python src/12\\\\\\\_insert\\\\\\\_d8\\\\\\\_closure\\\\\\\_data.py
```

Uygun vakalar için kapanış özeti ve ekip katkı notu oluşturulur.

### 12\. Veritabanını doğrulama

```bash
python src/13\\\\\\\_final\\\\\\\_database\\\\\\\_validation.py
```

Her ana veri üretiminden sonra bu kontrolün çalıştırılması önerilir.

### 13\. Analiz ve çözüm öneri çıktılarını üretme

```bash
python src/python\\\\\\\_analysis.py
python src/solution\\\\\\\_recommendation.py
```

### 14\. Power BI veri dosyalarını üretme

```bash
python src/powerbi\\\\\\\_export.py
python src/powerbi\\\\\\\_8d\\\\\\\_export.py
```

### 15\. Power BI raporunu yenileme

`TemsaFieldComplaintsDashboard.pbix` dosyasını açın, CSV kaynak yollarını kendi proje klasörünüze göre düzenleyin ve **Refresh** işlemini çalıştırın.

\---

## Üretilen Çıktılar

### Ana analiz çıktıları

* `complaints\\\\\\\_for\\\\\\\_analysis.csv`
* `category\\\\\\\_summary.csv`
* `failure\\\\\\\_mode\\\\\\\_summary.csv`
* `status\\\\\\\_summary.csv`
* `severity\\\\\\\_summary.csv`
* `model\\\\\\\_summary.csv`
* `monthly\\\\\\\_summary.csv`
* `category\\\\\\\_pareto.csv`
* `failure\\\\\\\_mode\\\\\\\_pareto.csv`
* `root\\\\\\\_cause\\\\\\\_summary.csv`
* `root\\\\\\\_cause\\\\\\\_pareto.csv`
* `root\\\\\\\_cause\\\\\\\_count\\\\\\\_pareto.csv`
* `root\\\\\\\_causes\\\\\\\_for\\\\\\\_analysis.csv`
* `failure\\\\\\\_mode\\\\\\\_root\\\\\\\_cause\\\\\\\_summary.csv`

### Çözüm öneri çıktıları

* `solution\\\\\\\_candidates.csv`
* `top\\\\\\\_solution\\\\\\\_recommendations.csv`
* `priority\\\\\\\_solution\\\\\\\_recommendations.csv`
* `solution\\\\\\\_summary.csv`
* `solution\\\\\\\_type\\\\\\\_summary.csv`

### Power BI ana tablo çıktısı

* `powerbi\\\\\\\_main\\\\\\\_table.csv`

Bu tablo, şikâyet verisi ile seçilen en iyi kök neden–çözüm önerisini bire bir birleştirir.

### Power BI 8D ve TRIZ çıktıları

* `powerbi\\\\\\\_8d\\\\\\\_cases.csv`
* `powerbi\\\\\\\_8d\\\\\\\_steps.csv`
* `powerbi\\\\\\\_8d\\\\\\\_actions.csv`
* `powerbi\\\\\\\_8d\\\\\\\_root\\\\\\\_cause\\\\\\\_analysis.csv`
* `powerbi\\\\\\\_triz\\\\\\\_analysis.csv`
* `powerbi\\\\\\\_triz\\\\\\\_case\\\\\\\_portfolio.csv`

\---

## Veri Kalitesi ve Doğrulama

`13\\\\\\\_final\\\\\\\_database\\\\\\\_validation.py` veritabanını uçtan uca kontrol eder. Kontroller yalnızca satır sayısına bakmaz; süreç mantığını da doğrular.

Başlıca kontrol grupları:

|Kontrol grubu|Örnek kontroller|
|-|-|
|SQLite bütünlüğü|`quick\\\\\\\_check`, yabancı anahtar ihlalleri|
|Temel sayılar|120 şikâyet, 120 vaka, vaka başına 8 adım|
|Durum–8D uyumu|Doğrulama Bekliyor → D1–D3, İnceleniyor → D4–D7, Çözüldü → D8|
|Tarih tutarlılığı|Çözüm ve tamamlanma tarihlerinin başlangıçtan önce olmaması|
|Adım yaşam döngüsü|Önceki adımlar tamamlandı, mevcut adım devam ediyor, sonraki adımlar başlanmadı|
|Takım yapısı|Her vakada tam bir takım lideri|
|D4 kök neden|D5 ve sonrası için doğrulanmış birincil kök neden|
|TRIZ çelişki seviyesi|Her çelişkide tam bir PRIMARY ve en fazla iki SUPPORTING|
|TRIZ vaka portföyü|Her uygun vakada tam bir CASE\_PRIMARY|
|Aksiyon zinciri|D3, D5, D6 ve D7 aksiyon sayılarının ulaşılan vaka sayılarıyla uyumu|
|D8 kapanış|Kapanış özeti, ekip notu ve tamamlanmış D7 aksiyonu|

Mevcut veritabanı üzerinde **44 kontrolün tamamı başarıyla geçmiştir** ve başarısız kontrol sayısı sıfırdır.

\---

## Mevcut Veri Seti Özeti

Aşağıdaki değerler yüklenen güncel SQLite veritabanı anlık görüntüsüne aittir:

### Temel veri

|Kayıt türü|Sayı|
|-|-:|
|Araç modeli|19|
|Şikâyet kategorisi|8|
|Arıza türü|33|
|Şikâyet|120|
|Kök neden|26|
|Çözüm|26|
|Şikâyet–kök neden ilişkisi|144|
|Kök neden–çözüm ilişkisi|38|

### 8D verisi

|Kayıt türü|Sayı|
|-|-:|
|8D vakası|120|
|8D adımı|960|
|Ekip üyesi kaydı|379|
|Vaka değerlendirmesi|120|
|Kök neden analiz kaydı|131|
|Aksiyon|424|

### TRIZ verisi

|Kayıt türü|Sayı|
|-|-:|
|TRIZ prensibi|40|
|Mühendislik parametresi|39|
|Çelişki matrisi hücresi|1.521|
|Matris–prensip ilişkisi|4.201|
|Çelişki seviyesinde TRIZ değerlendirmesi|994|
|Vaka seviyesinde TRIZ portföy kaydı|895|

### Şikâyet durum dağılımı

|Durum|Sayı|
|-|-:|
|Doğrulama Bekliyor|13|
|İnceleniyor|18|
|Çözüldü|89|

### 8D mevcut aşama dağılımı

|Aşama|Sayı|
|-|-:|
|D2|5|
|D3|8|
|D4|1|
|D5|3|
|D6|3|
|D7|11|
|D8|89|

### Aksiyon dağılımı

|Disiplin|Aksiyon türü|Sayı|
|-|-|-:|
|D3|Geçici Aksiyon|115|
|D5|Kalıcı Düzeltici Aksiyon|106|
|D6|Doğrulama Aksiyonu|103|
|D7|Önleyici Aksiyon|100|

\---

## Sınırlamalar

1. **Veri sentetiktir.** Sonuçlar gerçek saha oranı veya kurumsal performans göstergesi olarak yorumlanmamalıdır.
2. **Puanlar proje kurallarıdır.** Güven, etkililik, etki ve TRIZ uygunluk ağırlıkları gerçek kullanım öncesinde uzman görüşü ve tarihsel veriyle kalibre edilmelidir.
3. **TRIZ uygunluk puanı standart TRIZ metriği değildir.** Açıklanabilir sıralama amacıyla projeye özel geliştirilmiştir.
4. **D6 başarısızlık seçeneği şemada vardır**, ancak mevcut sentetik süreçte tamamlanmış D6 kayıtları başarılı kabul edilmektedir.
5. **Sistem üretim ortamı uygulaması değildir.** Kullanıcı yetkilendirmesi, API, loglama, veri gizliliği, hata izleme ve çok kullanıcılı işlem yönetimi eklenmemiştir.
6. **Power BI kaynak yolları yereldir.** Proje başka bilgisayara taşındığında veri kaynağı yollarının güncellenmesi gerekir.
7. **Makine öğrenmesi kullanılmamaktadır.** Çözüm önerileri kural tabanlı, ilişkisel ve açıklanabilir puanlama yöntemine dayanır.

\---

## Geliştirme Fikirleri

* Anonimleştirilmiş gerçek veriyle kural ve ağırlıkların kalibre edilmesi
* Kullanıcı girişli web arayüzü veya masaüstü uygulaması
* REST API ile şikâyet ve 8D vaka yönetimi
* Rol tabanlı kullanıcı yetkilendirmesi
* Şikâyet ekleme, yorum ve dosya eki yönetimi
* Aksiyon gecikmesi ve SLA uyarıları
* E-posta veya Teams bildirimleri
* Veri üretim ve dışa aktarma akışının tek komutla çalıştırılması
* Birim testleri ve otomatik CI kontrolleri
* Power BI veri yenilemesinin otomatikleştirilmesi
* Tekrar eden arızalar için zaman serisi ve tahmin modelleri
* Kök neden sınıflandırması için doğal dil işleme desteği
* Çözüm etkililiğinin gerçek sonuçlarla geri beslenmesi
* TRIZ çözüm konseptlerinin uzman onay süreciyle yönetilmesi
* Sürümleme, değişiklik günlüğü ve veri sözlüğü eklenmesi

\---

## Proje Kazanımları

Bu çalışma yalnızca bir dashboard oluşturma çalışması değildir. Proje kapsamında:

* ilişkisel veritabanı tasarımı,
* SQL sorgulama,
* veri bütünlüğü,
* sentetik veri üretimi,
* Python ile veri analizi,
* açıklanabilir karar destek puanlaması,
* Pareto analizi,
* kök neden analizi,
* Balık Kılçığı sınıflandırması,
* 8D problem çözme metodolojisi,
* TRIZ teknik çelişki analizi,
* aksiyon ve doğrulama yönetimi,
* Power BI veri modelleme ve raporlama

tek bir uçtan uca sistem içinde birleştirilmiştir.

Projenin özü şudur: **şikâyeti yalnızca saymak değil, problemin izini kök nedenden kalıcı çözüme ve tekrarın önlenmesine kadar sürmek.**

\---

## Geliştirici

**Osman Cihan Çetinyalçın**  
Marmara Üniversitesi – Endüstri Mühendisliği  
TEMSA Saha Mühendisliği staj projesi

