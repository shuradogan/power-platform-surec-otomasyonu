// =====================================================================
//  Power Query (M) kaynakları
//  Parametreler: DataverseUrl (metin), CsvKlasoru (metin), KaynakModu ("Dataverse" | "CSV")
// =====================================================================

// ---------------------------------------------------------------------
// fnCsv: star-schema çıktısındaki CSV'yi tipleriyle okur (yerel/SharePoint)
// ---------------------------------------------------------------------
fnCsv = (tabloAdi as text, tipler as list) as table =>
let
    Kaynak = Csv.Document(
        File.Contents(CsvKlasoru & "\" & tabloAdi & ".csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Basliklar = Table.PromoteHeaders(Kaynak, [PromoteAllScalars = true]),
    Tipli = Table.TransformColumnTypes(Basliklar, tipler, "en-US")
in
    Tipli;

// ---------------------------------------------------------------------
// FactBakimOlayi – Dataverse'ten doğrudan (üretim) veya CSV (demo)
// ---------------------------------------------------------------------
FactBakimOlayi =
let
    Dataverse =
        let
            Kaynak = CommonDataService.Database(DataverseUrl),
            Kayit = Kaynak{[Schema = "dbo", Item = "ppa_bakimkaydi"]}[Data],
            Sutunlar = Table.SelectColumns(Kayit, {
                "ppa_kayitno", "ppa_ekipman", "ppa_tur", "ppa_baslangic", "ppa_bitis", "ppa_durusdk", "ppa_kaynak"
            }),
            // UTC -> İstanbul
            Yerel = Table.TransformColumns(Sutunlar, {
                {"ppa_baslangic", each DateTimeZone.SwitchZone(DateTimeZone.From(_), 3), type datetimezone},
                {"ppa_bitis", each if _ = null then null else DateTimeZone.SwitchZone(DateTimeZone.From(_), 3), type nullable datetimezone}
            }),
            Anahtarlar = Table.AddColumn(Yerel, "TarihKey", each
                Date.Year([ppa_baslangic]) * 10000 + Date.Month([ppa_baslangic]) * 100 + Date.Day([ppa_baslangic]), Int64.Type),
            Vardiya = Table.AddColumn(Anahtarlar, "VardiyaKey", each
                let s = Time.Hour(DateTimeZone.RemoveZone([ppa_baslangic])) in
                if s >= 8 and s < 16 then 1 else if s >= 16 then 2 else 3, Int64.Type),
            Acik = Table.AddColumn(Vardiya, "Acik", each if [ppa_bitis] = null then 1 else 0, Int64.Type),
            // Seçenek değeri 612000000 = Arıza -> OlayTuruKey 1 (DimOlayTuru ile aynı sıra)
            TurKey = Table.AddColumn(Acik, "OlayTuruKey", each [ppa_tur] - 612000000 + 1, Int64.Type),
            // Dataverse modunda DimEkipman de Dataverse'ten gelir; ilişki EkipmanId (GUID) üzerinden kurulur
            Adlar = Table.RenameColumns(TurKey, {
                {"ppa_ekipman", "EkipmanId"},
                {"ppa_kayitno", "KayitNo"}, {"ppa_durusdk", "DurusDk"}, {"ppa_kaynak", "Kaynak"},
                {"ppa_baslangic", "Baslangic"}, {"ppa_bitis", "Bitis"}
            })
        in
            Adlar,
    Csv = fnCsv("FactBakimOlayi", {
        {"EkipmanKey", Int64.Type}, {"OlayTuruKey", Int64.Type}, {"TarihKey", Int64.Type},
        {"VardiyaKey", Int64.Type}, {"Baslangic", type datetime}, {"Bitis", type datetime},
        {"DurusDk", type number}, {"Acik", Int64.Type}
    })
in
    if KaynakModu = "Dataverse" then Dataverse else Csv;

// ---------------------------------------------------------------------
// Diğer tablolar (CSV / SharePoint klasörü)
// ---------------------------------------------------------------------
DimEkipman = fnCsv("DimEkipman", {{"EkipmanKey", Int64.Type}});
DimOlayTuru = fnCsv("DimOlayTuru", {{"OlayTuruKey", Int64.Type}, {"PlanDisi", Int64.Type}});
DimVardiya = fnCsv("DimVardiya", {{"VardiyaKey", Int64.Type}});
DimTarih = fnCsv("DimTarih", {
    {"TarihKey", Int64.Type}, {"Tarih", type date}, {"Yil", Int64.Type}, {"AyNo", Int64.Type},
    {"Hafta", Int64.Type}, {"HaftaSonu", Int64.Type}
});
FactPlanliCalisma = fnCsv("FactPlanliCalisma", {{"EkipmanKey", Int64.Type}, {"TarihKey", Int64.Type}, {"PlanliSaat", type number}});
FactIoTDurus = fnCsv("FactIoTDurus", {{"EkipmanKey", Int64.Type}, {"TarihKey", Int64.Type}, {"VardiyaKey", Int64.Type}, {"SureDk", type number}});
FactSensorSaatlik = fnCsv("FactSensorSaatlik", {
    {"EkipmanKey", Int64.Type}, {"TarihKey", Int64.Type}, {"Saat", Int64.Type},
    {"Ortalama", type number}, {"Maksimum", type number}, {"AlarmAdet", Int64.Type}
});
