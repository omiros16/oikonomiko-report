"""Made-up accounting results («Λογιστικό Αποτέλεσμα», HTML) for the tests: clients and amounts that do not exist.
The totals agree with each other (result = sales - cost of sales - expenses; VAT balance = output - input - credit -
payments), as in a real export, so the files are saved to the database like real ones.
usage: python3 -I tests/fixtures/make_fixtures.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def eur(v):
    s = f'{abs(v):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return ('-' if v < 0 else '') + s


def page(name, afm, frm, to, sales, cost, exp, vat_out, vat_in, payroll, credit=0.0, paid=0.0, fixed=0.0, loss=0.0, dash=False, taxable=False):
    # dash: the line «Ζημιές Προηγούμενου Έτους» with «-» (not entered in the accounting program), as in real files;
    # taxable: the line «Φορολογητέο Αποτέλεσμα» = result - losses of the previous year
    result = round(sales - cost - exp, 2)
    bal = round(vat_out - vat_in - credit - paid, 2)
    rows = [
        ('Σύνολα Πωλήσεων', sales), ('Σύνολο Κόστους Πωληθέντων', cost), ('Σύνολα Δαπανών', exp),
        ('60 Αμοιβή Προσωπ.', payroll), ('Καθαρά Κέρδη' if result >= 0 else 'Καθαρές Ζημίες', result),
        ('ΦΠΑ Εκροών', vat_out), ('Μείον ΦΠΑ Εισροών', vat_in), ('Μείον Πιστ.Υπολ.Προηγ.Περ.', credit),
        ('Μείον Πληρωμές στο Δημόσιο', paid),
        ('Χρεωστικό Υπόλοιπο Περιόδου' if bal >= 0 else 'Πιστωτικό Υπόλοιπο Περιόδου', abs(bal)),
        ('Αγορές Παγίων', fixed),
    ]
    if loss:
        rows.append(('Ζημιές Προηγούμενου Έτους', loss))
    elif dash:
        rows.append(('Ζημιές Προηγούμενου Έτους', '-'))
    if taxable:
        rows.append(('Φορολογητέο Αποτέλεσμα', round(result - loss, 2)))
    tr = '\n'.join(f'<tr><td>{k}</td><td>{v if isinstance(v, str) else eur(v)}</td></tr>' for k, v in rows)
    return f'''<!DOCTYPE html>
<html lang="el"><head><meta charset="utf-8"><title>Λογιστικό Αποτέλεσμα</title></head><body>
<h1>Λογιστικό Αποτέλεσμα</h1>
<p>Στοιχεία Εταιρίας: {name} {afm}</p>
<p>Από: {frm} Έως: {to}</p>
<table>
{tr}
</table>
</body></html>
'''


FILES = {
    # a company with last year's same period
    '900000001_2026.html': ('ΔΟΚΙΜΗ ΑΛΦΑ ΑΕ', '900000001', '01/01/2026', '30/09/2026', 250000, 90000, 70000, 60000, 31000, 25000, 0, 12000, 8000),
    '900000001_2025.html': ('ΔΟΚΙΜΗ ΑΛΦΑ ΑΕ', '900000001', '01/01/2025', '30/09/2025', 210000, 80000, 68000, 50400, 28000, 23000, 0, 10000, 3000),
    # a quarter, last year with a loss
    '900000002_2026_Q1.html': ('ΔΟΚΙΜΗ ΒΗΤΑ ΙΚΕ', '900000002', '01/01/2026', '31/03/2026', 48000, 15000, 21000, 11520, 6300, 9000, 1200, 2000),
    '900000002_2025_Q1.html': ('ΔΟΚΙΜΗ ΒΗΤΑ ΙΚΕ', '900000002', '01/01/2025', '31/03/2025', 30000, 14000, 19000, 7200, 5900, 8500, 0, 1500),
    # losses of earlier years: one more line in «Παρατηρήσεις»
    '900000003_2026.html': ('ΔΟΚΙΜΗ ΓΑΜΜΑ ΟΕ', '900000003', '01/01/2026', '30/06/2026', 90000, 30000, 41000, 21600, 12000, 14000, 500, 4000, 0, 18000),
    # a very long name: the report does not fit without making it a little smaller
    # (the name is at most 240 characters in the file; the test types a longer one, as a user could)
    '900000004_2026.html': ('ΔΟΚΙΜΗ ΔΕΛΤΑ ΜΕΓΑΛΗ ΕΠΩΝΥΜΙΑ ΕΤΑΙΡΕΙΑΣ ΜΕ ΠΟΛΛΕΣ ΔΡΑΣΤΗΡΙΟΤΗΤΕΣ ΕΜΠΟΡΙΑΣ ΚΑΙ ΠΑΡΟΧΗΣ ΥΠΗΡΕΣΙΩΝ '
                            'ΤΕΧΝΙΚΗΣ ΥΠΟΣΤΗΡΙΞΗΣ ΜΟΝΟΠΡΟΣΩΠΗ ΙΔΙΩΤΙΚΗ ΚΕΦΑΛΑΙΟΥΧΙΚΗ ΕΤΑΙΡΕΙΑ',
                            '900000004', '01/01/2026', '30/09/2026', 120000, 40000, 50000, 28800, 14000, 16000, 0, 6000, 2500, 9000),
}
# «Φορολογητέο αποτέλεσμα» (V26): 11-month reports, the losses of the previous year from different places
T = dict(dash=True, taxable=True)
FILES_TAX = {
    # last year's whole year in the database with a loss of 5.000,00; this year's file does not have it yet («-»)
    '900000005_2025_full.html': (('ΔΟΚΙΜΗ ΕΨΙΛΟΝ ΟΕ', '900000005', '01/01/2025', '31/12/2025', 60000, 5000, 60000, 14400, 13000, 0), T),
    '900000005_2026_11m.html': (('ΔΟΚΙΜΗ ΕΨΙΛΟΝ ΟΕ', '900000005', '01/01/2026', '30/11/2026', 80000, 6000, 50000, 19200, 12000, 0), T),
    # the same period, with a different loss written in the file: 4.000,00 against 5.000,00 of the database
    '900000005_2026_11m_4000.html': (('ΔΟΚΙΜΗ ΕΨΙΛΟΝ ΟΕ', '900000005', '01/01/2026', '30/11/2026', 80000, 6000, 50000, 19200, 12000, 0), dict(loss=4000, taxable=True)),
    # nothing anywhere: typed by hand
    '900000006_2026_11m.html': (('ΔΟΚΙΜΗ ΖΗΤΑ ΑΕ', '900000006', '01/01/2026', '30/11/2026', 50000, 0, 30000, 12000, 7000, 0), T),
    # a business that started on 05/06/2025: last year's record needs the one confirmation
    '900000007_2025_start.html': (('ΔΟΚΙΜΗ ΗΤΑ ΙΚΕ', '900000007', '05/06/2025', '31/12/2025', 10000, 0, 12000, 2400, 2800, 0), T),
    '900000007_2026_11m.html': (('ΔΟΚΙΜΗ ΗΤΑ ΙΚΕ', '900000007', '01/01/2026', '30/11/2026', 40000, 0, 25000, 9600, 6000, 0), T),
    # only this year's file has the loss
    '900000008_2026_11m.html': (('ΔΟΚΙΜΗ ΘΗΤΑ ΟΕ', '900000008', '01/01/2026', '30/11/2026', 30000, 0, 20000, 7200, 4800, 0), dict(loss=1500, taxable=True)),
}

if __name__ == '__main__':
    for n, (a, kw) in FILES_TAX.items():
        open(os.path.join(HERE, n), 'w', encoding='utf-8').write(page(*a, **kw))
        print(n)
    for n, a in FILES.items():
        open(os.path.join(HERE, n), 'w', encoding='utf-8').write(page(*a))
        print(n)
