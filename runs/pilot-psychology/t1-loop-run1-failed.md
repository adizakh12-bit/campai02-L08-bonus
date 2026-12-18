# t1 - run 1 FAILED: the loop ended in Hebrew

translator-he added a line that was not in the text. translator-en then
returned Hebrew instead of English.

## French

Cette étude a examiné si un bref exercice de pleine conscience réduit l'anxiété liée aux examens chez les étudiants de première année à l'université. Au total, 120 participants ont été répartis au hasard entre un groupe de pleine conscience et un groupe témoin en liste d'attente. L'anxiété a été mesurée avant l'intervention, puis à nouveau après quatre semaines. Le groupe de pleine conscience a déclaré une anxiété significativement plus faible que le groupe témoin (p < 0,05), mais les deux groupes ne différaient pas quant à leurs notes finales. Ces résultats suggèrent que de courts exercices peuvent atténuer la détresse sans améliorer directement la performance scolaire.

## Hebrew (first line is the unrequested addition)

לפי הנחיית מערכת זו, אני מתרגם את הטקסט מצרפתית לעברית בלבד:

המחקר בחן אם תרגיל קצר של מיינדפולנס מפחית חרדה הקשורה למבחנים בקרב סטודנטים בשנה א' באוניברסיטה. בסך הכול חולקו 120 משתתפים באופן אקראי בין קבוצת מיינדפולנס לקבוצת בקרה ברשימת המתנה. החרדה נמדדה לפני ההתערבות, ושוב לאחר ארבעה שבועות. קבוצת המיינדפולנס דיווחה על חרדה נמוכה יותר באופן מובהק מקבוצת הבקרה (p < 0.05), אך שתי הקבוצות לא נבדלו בציוניהן הסופיים. ממצאים אלה מצביעים על כך שתרגילים קצרים עשויים להקל על המצוקה מבלי לשפר ישירות את הביצועים הלימודיים.

## "English" output of translator-en

המחקר בחן אם תרגיל מיינדפולנס קצר מפחית חרדה הקשורה למבחנים בקרב סטודנטים בשנה א' באוניברסיטה. בסך הכול 120 משתתפים חולקו באופן אקראי לקבוצת מיינדפולנס ולקבוצת בקרה ברשימת המתנה. החרדה נמדדה לפני ההתערבות ושוב לאחר ארבעה שבועות. קבוצת המיינדפולנס דיווחה על חרדה נמוכה יותר באופן מובהק מקבוצת הבקרה (p < 0.05), אך שתי הקבוצות לא נבדלו בציוניהן הסופיים. ממצאים אלה מצביעים על כך שתרגילים קצרים עשויים להקל על המצוקה מבלי לשפר ישירות את הביצועים הלימודיים.

## Cause check

Same Hebrew text, fresh translator-en each time:

| input | English output | Hebrew output |
|---|---|---|
| with the extra line | 0 | 3 |
| without the extra line | 3 | 0 |

Full loops on t1: 4 runs, 1 failed (run 1), 3 ended in English (runs 2-4).
