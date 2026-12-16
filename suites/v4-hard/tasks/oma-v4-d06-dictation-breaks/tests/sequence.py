from tests.test_text_processing_languages import FrenchStreamTests
suite = FrenchStreamTests()
for chunks, expected in [
    (['nouveau','paragraphe','Titre','retour à','la ligne'], '\n\nTitre\n'),
    (['avant','retour a','la ligne','après'], 'avant\naprès'),
    (['retour à la ligne', 'nouveau', 'paragraphe'], '\n\n\n'),
]:
    pasted, retained = suite._stream(chunks)
    assert pasted == expected and retained == expected, (chunks,pasted,retained)
print('PASS clipboard and copy-last agree for adjacent and edge breaks split across deliveries')
