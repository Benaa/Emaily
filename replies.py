def options(doc, facts):
    policy = facts["policy"]
    sentences = {
        "P11":["Prosíme o detail poškození skla a fotografii celého okna vozidla."],
        "P10":["Prosíme o číslo policejního protokolu k odcizení vozidla."],
        "P01":["Pro posouzení škody prosím doplňte fotografie poškození a společný záznam o nehodě, pokud jste je již neposlali.",
               "Pokud jste podklady ještě neposlali, prosíme o fotografie poškození a společný záznam o nehodě."],
        "P02":["Případ jsme předali specialistovi na újmy na zdraví. Lékařské zprávy nám prosím neposílejte e-mailem.",
               "Další postup s vámi projde specialista na újmy na zdraví. Lékařské zprávy prosím neposílejte běžným e-mailem."],
        "P03":["Vaši stížnost jsme předali týmu stížností k přezkoumání.", "Potvrzujeme přijetí vaší stížnosti. Příslušný tým váš podnět prověří."],
        "P04":[f'Aktuální stav škody {facts.get("claim")}: {facts.get("status")}.']
    }
    return {"opening":[f"Dobrý den,\n\nděkujeme za zprávu ke smlouvě {policy}.",
                       f"Dobrý den,\n\npotvrzujeme přijetí zprávy ke smlouvě {policy}."],
            "body":sentences[doc], "closing":["S pozdravem\nTým pojišťovny","S přáním hezkého dne\nTým pojišťovny"]}
