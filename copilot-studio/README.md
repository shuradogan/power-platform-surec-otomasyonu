# Copilot Studio – SOP Asistanı

Kurum içi SOP ve prosedür dokümanlarından **kaynak göstererek** cevap veren asistan.
Dokümanlarda karşılığı olmayan veya asistanın kapsamı dışında kalan sorular ilgili birime yönlendirilir.

## Yapı

```
copilot-studio/
├── agent-instructions.md         Ajan talimatları (sistem mesajı)
├── bilgi-kaynaklari.yaml         SharePoint bilgi kaynakları ve ayarlar
├── birim-yonlendirme.csv         Kapsam dışı sorular için birim eşleme tablosu
└── topics/
    ├── sop-soru-cevap.yaml       Generative answers + kaynak gösterme + geri bildirim
    ├── kapsam-disi-yonlendirme.yaml
    └── selamlama.yaml
```

Topic dosyaları Copilot Studio'daki **kod editörü** (topic → `...` → *Open code editor*) formatındadır;
kopyalanıp yapıştırılarak içe alınabilir. `cr8a1_` öneki ortamdaki şema adıyla değiştirilmelidir.

## Kurulum adımları (Developer sandbox)

1. SharePoint'te `SOP-Kutuphanesi` doküman kütüphanesini oluşturun, meta veri sütunları:
   `Birim`, `DokumanNo`, `RevizyonNo`, `YururlukTarihi`.
2. Copilot Studio → yeni ajan → *Knowledge* → SharePoint → kütüphane URL'si.
3. *Settings → Generative AI*: "Use general knowledge" **kapalı**, "Allow ungrounded responses" **kapalı**.
   Böylece asistan yalnızca dokümanlardan cevap verir.
4. `agent-instructions.md` içeriğini *Instructions* alanına yapıştırın.
5. Topic'leri kod editörü ile ekleyin.
6. `Birim Bul` ve `Asistan Log Yaz` akışlarını (bkz. `power-automate/`) bağlayın.
7. *Channels → Teams and Microsoft 365 Copilot* ile yayımlayın.

## Tasarım kararları

- **Kaynak zorunlu:** Cevap, en az bir doküman alıntısı yoksa gösterilmez; kullanıcı yönlendirme akışına düşer.
- **Kapsam dışı ≠ hata:** Bulunamayan soru loglanır; haftalık raporda "en çok sorulan cevapsız konular"
  doküman eksiklerini göstermek için kullanılır.
- **Kişisel veri yok:** Log'a soru metni değil, konu özeti (ilk 200 karakter, maskelenmiş) yazılır.
