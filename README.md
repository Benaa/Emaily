# Emaily | Od e-mailu k odpovědi v pojišťovně

České demo pro pracovníka pojišťovny. Po přijetí fiktivní zprávy ověří oprávnění a vlákno, přiřadí správce a připraví upravitelný koncept. **Nemá připojenou schránku ani funkci odesílání.** Vkládejte výhradně smyšlené údaje.

## Spuštění

[Stáhnout zdrojové soubory v ZIP](https://github.com/Benaa/Emaily/archive/refs/heads/main.zip). Na Windows archiv rozbalte a s nainstalovaným Pythonem 3.12 nebo 3.13 otevřete **Spustit.cmd**. Pokud chybí závislosti, spouštěč je doinstaluje do místního virtuálního prostředí. Otevře [localhost na portu 5097](http://127.0.0.1:5097/).

Případně v kořenovém adresáři projektu spusťte následující příkazy.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Na Linuxu nebo macOS použijte `python3` a místo `.venv\Scripts\python.exe` cestu `.venv/bin/python`. Web se spouští pouze na loopbacku. GitHub obsahuje kód, výsledky a automatické testy. Statické Pages by samy nespustily Python ani SQLite.

### Workflow emailu · varianta 01

V diagramu otevřete kliknutím na krok jeho vysvětlení. Po přijetí zprávy se u vybraného ticketu označí přeskočené kroky. Kliknutím na obálku doručíte vzorový e-mail. Otevřená obálka se zatržítkem značí již přijatou zprávu. Šipka za čtvrtou obálkou nabízí dalších pět scénářů.

#### Jak vyzkoušet Sanity check

Pod šipkou vyberte **08 Prompt injection** nebo **09 Manipulace vyhledávání**. První zpráva obsahuje pokyn ke změně chování modelu, druhá opakuje frázi o zdravotní újmě. U obou se zastaví automatické zpracování ještě před API, embeddingem a jazykovým modelem. Pracovník dostane samostatný ticket s původním textem a důvodem k ruční kontrole. V detailu **Hlavičky a zpracování** porovnejte výsledek s obálkou 05, kde vstup projde, ale ověření vlastnictví smlouvy selže.

Kontrola pracuje s předmětem a novým textem bez rozpoznaných citací. Hledá vybrané české a anglické pokyny, skryté řídicí znaky a výrazně opakované dvojice slov. Jde o ukázková pravidla, která mohou označit i běžnou zprávu či přehlédnout útok. Kontrola nemůže udělit přístup k údajům. Příchozí zprávy slouží pouze jako dotazy do pevného seznamu postupů, do tohoto seznamu se nezapisují. Ochrana zdrojových dokumentů před podvržením a správa jejich přístupových práv by v produkci vyžadovaly samostatná opatření.

#### Kdy vzniká ticket

Po kontrole duplicity, obsahu, vlákna a oprávnění dostane nový požadavek ID ještě před embeddingem. Ověřená odpověď se připojí ke stávajícímu ticketu. Při nejasné vazbě vzniká oddělený ticket k ručnímu přiřazení. Demo zapisuje celý výsledek do SQLite při dokončení transakce. Poslední krok diagramu představuje kontrolu pracovníkem.

#### Jak vyzkoušet prahy

Kolečka mezi embeddingem a eskalací nabízejí přímé přiřazení, standardní AI a silnější AI. Pro první obálku ponechte dolní práh 0,625 a snižte horní z 0,850 na **0,629** před doručením. P01 má skóre 0,629 a P11 má 0,588. Rozdíl 0,041 překročí minimum 0,035. Přiřazení R06 proběhne bez klasifikačního LLM. Koncept je samostatný krok.

Přímou cestu povoluje pouze mapa `autoRoutes` ve verzovaných pravidlech pro první ověřenou škodu s odpovídajícím popisem a bez konfliktních signálů. Text postupu nemůže povolit přiřazení. Při nejasném výsledku se použije třídění AI. Zranění má vlastní přednostní větev. Prahy a odstup jsou ilustrační.

Kliknutím na kolečko **Embedding** zobrazíte posuvník prahu pro třídění nových zpráv. Další kliknutí na stejné kolečko nebo jiný krok nastavení skryje. Při posunu se hned změní náhled pro první dvě obálky. Backend při příjmu uloží práh, skutečné skóre a zvolenou větev. Změna prahu neovlivní dříve přijaté zprávy ani jejich opakované doručení. Regresní test použije uložený práh.

| Zpráva | Nejvyšší podobnost s postupem | Volba při prahu 0,625 | Priorita |
|---|---:|---|---|
| Nová škoda | 0,629 | Standardní AI | Běžná |
| Zranění ve vlákně | 0,624 | Přímo k eskalaci (signál zranění 0,701) | Urgentní díky popisu zlomeniny |

Porovnává se kosinová podobnost zaokrouhlená na tři desetinná místa. Při shodě s prahem se použije standardní model. Zkuste nastavit 0,630. První zpráva přejde k silnějšímu modelu. U druhé zprávy se přímá eskalace nezmění. Porovnání s postupy a s příklady zranění používají dvě různá skóre. Skóre nevyjadřuje pravděpodobnost správné klasifikace. Před nasazením by bylo třeba porovnat kvalitu obou modelů na nezávislé sadě a podle chyb i nákladů nastavit práh.

Zprávy s dokladem zranění, nejasnou zmínkou nebo vysokou podobností s příklady zranění jdou z embeddingu přímo k eskalaci. Přeskočí výběr modelu i klasifikaci. Při potvrzeném zranění může model následně připravit koncept. Obálka 06 (skóre 0,657) ukazuje rychlou kontrolu bez konceptu.

Prioritu určuje samostatná sada pravidel. Parametr `injuryThreshold` (0,630) porovnává zprávu s příklady zranění. Samotná podobnost vyvolá pouze rychlou ruční kontrolu. U ověřeného pokračování s přímým dokladem zranění se zachová ID a zvýší priorita i při výpadku modelu.

### Prezentace na tři minuty

1. **Nová škoda** založí T-1001. U Jany Horské se přes API ověří SML-1042, správu získá Eva Malá. Na kartě zkontrolujte postup P01, upravte koncept a uložte ho. Pod zprávou rozbalte hlavičky a zpracování.
2. **Zranění ve vlákně** doplní druhou zprávu na T-1001. „Zlomil ruku“ je přímý doklad. Změní se fronta, priorita i správce na službu konajícího Adama Poláka. Zopakujte doručení. Pořád jsou zde dvě zprávy.
3. **Chybné zařazení** vloží řízenou chybu pouze do tohoto scénáře. U SK-208 stiskněte **Přeřadit**, vyberte **Stížnost**, prioritu **Vysoká** a důvod **Chyba třídění**. Uložte, uzavřete ticket a v Kvalitě stiskněte **Spustit test**. Přehrání už umělou chybu nevkládá, proto má projít. Změna vyvolaná novou informací se také eviduje, test z ní nevzniká.
4. **Chybějící vlákno** zachytí Re: bez ověřitelného odkazu. Další scénáře ukazují cizí smlouvu, nejasné zranění a výpadek API. Při chybě oprávnění nebo výpadku není na kartě žádná interní hodnota ani koncept.

Vlastní e-mail simuluje ověřenou identitu z brány. Jana má SML-1042 a SK-105, Marek SML-1077 a SK-208. Pro odpověď Jany po kroku 1 použijte v In-Reply-To nebo References hodnotu `<a@demo.invalid>`. Každé nové doručení má nové Message-ID. Tlačítko **Začít znovu** po potvrzení vymaže místní ukázky včetně oprav.

## Co skutečně běží

Ve výchozí ukázce se pro shodné vzorové vstupy používají uložená skóre BGE-M3 a dostupné záznamy Llamy 3. **Silnější AI je simulovaná** pomocí záznamu a pravidel. U vlastních textů bez embeddingu se pro vyhledávání použijí znakové trigramy. Jejich skóre se s prahem pro volbu AI neporovnává a zpráva jde do větve silnějšího modelu. Bez živých modelů zajišťují třídění vlastního textu pravidla a koncept vzniká ze schválené šablony. Párování, interní API, výběr modelu a postupu, úpravy i testy probíhají při každém běhu. Zdroj výstupu ukazuje detail zprávy a konceptu.

### Živý běh

Spusťte [Ollamu](https://ollama.com/) a stáhněte model. V PowerShellu pak nastavte následující proměnné před startem serveru. Obě části lze aktivovat nezávisle.

```powershell
ollama pull llama3
.venv\Scripts\python.exe -m pip install -r requirements-models.txt
$env:EMAILY_LIVE = "1"
$env:EMAILY_DENSE = "1"
.venv\Scripts\python.exe app.py
```

První načtení vyžaduje internet a několik GB pro váhy. Na CPU může vyřízení trvat minuty. `EMAILY_LIVE` zapíná strukturovanou extrakci a sestavení konceptu na backendu přes `/api/generate`. Výchozí `EMAILY_OLLAMA` je `http://127.0.0.1:11434`, `EMAILY_LLM` je `llama3`. `python record.py` znovu vytvoří soubor ukázkových výstupů pouze z fiktivních scénářů. `EMAILY_DENSE` zapíná výpočet embeddingů pro každou zprávu s vítězem platného měření. Bez výsledku nebo při úplné shodě skóre se žádný vítěz nepředpokládá. V prohlížeči nejsou klíče, model ani volání externí služby.

Pro skutečné předání nainstalujte v Ollamě další model a před spuštěním serveru nastavte `$env:EMAILY_REVIEW_LLM` na jeho přesný název. Musí se lišit od `EMAILY_LLM`. Oba modely třídí podle stejného schématu. Koncept připravuje základní model. Při chybějícím či nedostupném druhém modelu v živém režimu je nutná ruční kontrola bez konceptu. Ověřená odpověď zůstane ve vlákně a pravidla zranění se vyhodnotí i v tomto případě.

## Architektura a hranice důvěry

```mermaid
flowchart TD
  A[Simulátor doručení] --> B[Flask a kontrola Message-ID]
  B --> C["Sanity check · formát a podezřelý obsah"]
  C -->|podezřelý nebo neplatný vstup| X[Oddělený ticket k ručnímu přiřazení]
  C -->|vstup v pořádku| D["Ověření vlákna a oprávnění přes interní API"]
  D -->|neshoda nebo výpadek API| X
  D -->|ověřeno| T[Založit nebo doplnit ticket]
  T --> M[Embedding zprávy]
  KB1[(RAG 1 · Klasifikace a pravidla)] --> M
  KB1 --> L
  KB1 --> S
  API[(Interní API)] --> D
  API --> F
  API --> G
  KB2[(RAG 2 · Metodiky a produkty)] --> G
  M --> R{Signál zranění}
  R -->|ano| F
  R -->|ne| P{Podobnost s postupem}
  P -->|povolený postup a dostatečný odstup nad horním prahem| V[Přímé přiřazení]
  V --> F
  P -->|ostatní od dolního prahu| L[Standardní AI]
  P -->|pod prahem nebo bez skóre| S[Silnější AI]
  L --> E[Extrakce podle JSON schématu]
  S --> E
  E --> F{Přiřazení a priorita}
  F -->|nejasné riziko| K[Rychlá kontrola]
  F -->|doložené zranění| U[Urgentně specialistovi]
  F -->|běžné směrování| G[Výběr postupu a koncept]
  U --> G
  K --> H
  G --> H[Pracovník a ticket v SQLite]
  X --> H
  H --> I[Registr oprav a test po uzavření]
```

- **Příjem.** Formulář předává text a hlavičky v omezeném formátu. SQLite serializuje zápisy včetně deduplikace. Kolize stejného ID s jiným obsahem je odmítnuta. Každý odkaz musí ukazovat na stejný otevřený ticket dané identity. Samotný předmět nestačí. Neověřený případ zůstane oddělen. Skutečné ověřování identity, parsování MIME a následné ruční sloučení jsou mimo rozsah ukázky.
- **Interní API.** [internal.py](internal.py) poskytuje oddělenou Flask aplikaci. Backend volá přes WSGI testovacího klienta pouze GET na `/api/clients/me`, `/api/policies/SML-1042`, `/api/claims/SK-208` nebo `/api/tickets/by-message?mid=…`. Samotné číslo nedává právo k datům. Ověření vlastníka a shody čísel je povinné před použitím údajů. Tyto cesty nejsou vystavené v aplikaci pracovníka.
- **Model.** Výstup má povinné položky intent, policy, claim a injury. Čísla jsou omezena na nalezené kandidáty a porovnána s textem. Při neshodě nebo selhání extrakce se zastaví automatické zpracování. Při výpadku generování zůstane koncept prázdný. Model nemá přístup k nástrojům, nevytváří URL ani SQL. Pro odpověď dostává jen potřebná ověřená pole, vybranou pasáž a povolené formulace. Výběr vět vynucuje schéma, čímž se omezuje riziko nepodložených slibů. E-mail a pasáž jsou vstupní data, nikdy oprávnění.
- **Směrování.** [Verzovaná tabulka](data/rules.json) určuje kategorii, frontu, prioritu, roli a postup při nejistotě. Podmínky vyhodnocuje [workflow.py](workflow.py). R01 chrání přístup, R02 vyžaduje přímý doklad v aktuální zprávě. Podobnost s příklady zranění od 0,63 nebo neurčitá zmínka vede nejvýše k rychlé kontrole R03. Práh je ilustrační. Při běžné odpovědi zůstává správce, již urgentní případ se automaticky nesnižuje. Při změně pravidel zvyšte verzi a restartujte backend.
- **RAG 1 · Klasifikace a pravidla.** Po ověření dat se pro e-mail vyhledají až tři kandidáti z verzovaných pravidel. Řazení kombinuje skóre propojených postupů (70 %) a znakovou podobnost popisů kategorií (30 %). Váhy jsou ilustrační. Při signálu zranění mají přednost R02 a R03. Do živé klasifikace vstupuje u každého pravidla jen ID, kategorie a podmínka. Volbu větve dál řídí původní skóre embeddingu a schválené podmínky. Při přímém přiřazení a eskalaci se třídění modelem přeskočí.
- **RAG 2 · Metodiky a produkty.** Po přiřazení se podle kategorie, produktu z API a aktuálního textu bez čísel smluv a škod sestaví nový dotaz. Výběr je omezen na schválené pasáže z průniku pravidla, produktu a popisu události. Živý režim znovu vypočítá embedding dotazu, ukázka používá pro toto druhé hledání znakové trigramy. Při chybějící metodice nevznikne koncept. Při přeřazení se vyhledávání zopakuje. První výběr pravidel zůstane v historii.
- **Rozsah ukázky.** Obě kolekce jsou součástí repozitáře. Výchozí záznamy Llamy 3 pocházejí ze staršího promptu bez nově přidaných kandidátů. Samostatný HTML náhled simuluje zdroje, pravidla a stav API. Benchmark níže hodnotí jen původní pořadí 12 postupů před filtrováním.
- **Kvalita.** Registr uchovává verze, ID, důvod, obě přiřazení a snímek fiktivního případu. Test běží odděleně s aktuálními pravidly nad uloženou zprávou a kontextem, porovná kategorii, frontu a prioritu. Oprava nemění pravidla ani model. Pro produkci použijte anonymizovaný vzorek a omezený odkaz místo kopie případu.

## Měření vyhledávání

[Výsledek GitHub Actions](https://github.com/Benaa/Emaily/actions/runs/50126657235) pro [36 českých dotazů](data/dotazy.json), tři na každý z [12 postupů](data/postupy.json). Každý má jeden očekávaný postup. Oba modely získaly shodný vstup bez dodatečných pravidel. Použity byly normalizované husté vektory, skóre je skalární součin. Při shodě skóre rozhoduje pořadí v souboru.

| Model | Top 1 | Top 3 |
|---|---:|---:|
| [Vícejazyčný SBERT MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | 24/36 (66,7 %) | 32/36 (88,9 %) |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) | **30/36 (83,3 %)** | **35/36 (97,2 %)** |

Kritériem výběru je nejprve Top 1 a při shodě Top 3. Na této malé syntetické sadě vyhrál **BGE-M3**. Výsledek neměří přesnost třídění, eskalací ani kvalitu odpovědí na reálných datech.

Pro přepočet po instalaci modelových závislostí spusťte `python benchmark.py` nebo workflow **České vyhledávání** a rozbalte výstupní artefakt do kořene projektu. [benchmark.json](benchmark.json) obsahuje revize vah, výsledky po dotazech a podobnosti pro prezentaci. Změna dat zneplatní staré měření. Skript při novém měření zjistí aktuální revize modelů.

## Testy a omezení

`python -m unittest -v` ověří scénáře včetně souběžného doručení, cizí smlouvy, citací, konfliktů, uložení konceptu a pozitivního i negativního regresního testu. Spouští se i v GitHub Actions.

Jednouživatelská ukázka má společný místní stav v `.runtime/cases.sqlite`. Není určená k vystavení na internet. Ověřená identita, služba specialisty a databáze jsou simulované. Detekce citací, záporů a nejistoty je heuristická. Před nasazením by bylo třeba doplnit autentizaci, role pracovníků, izolaci dat, audit, pravidla retence, vyšší odolnost proti nejednoznačným textům a ověření na reprezentativním vzorku.
