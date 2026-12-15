import os
import tempfile
import unittest

# Isolate even the database created at import time.
with tempfile.TemporaryDirectory() as startup:
    os.environ['FEATUREFLOW_DB'] = os.path.join(startup, 'startup.sqlite3')
    import server
    del os.environ['FEATUREFLOW_DB']


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        server.DB = os.path.join(self.tmp.name, 'test.sqlite3')
        server.app.config['TESTING'] = True
        server.init()
        self.client = server.app.test_client()

    def login(self, name='tiago'):
        response = self.client.post('/api/login', json={
            'email': name + '@roadmap.pt', 'password': 'Demo12345!'
        })
        self.assertEqual(response.status_code, 200)
        return response.json['user']

    def call(self, method, path, expected=200, **data):
        response = self.client.open('/api' + path, method=method, json=data)
        self.assertEqual(response.status_code, expected, response.get_data(as_text=True))
        return response.json

    def test_authentication(self):
        self.call('GET', '/me', 401)
        self.call('POST', '/login', 401, email='tiago@roadmap.pt', password='wrong')
        user = self.login()
        self.assertEqual(self.call('GET', '/me')['user'], user)
        self.call('POST', '/logout')
        self.call('GET', '/me', 401)

    def test_create_and_history(self):
        self.login()
        item = self.call('POST', '/requests', 201, title='Novo pedido', description='Descrição válida')['item']
        self.assertEqual(item['status'], 'Pendente')
        detail = self.call('GET', f"/requests/{item['id']}")
        self.assertEqual(detail['history'][0]['kind'], 'Criação')
        server.init()
        self.assertEqual(self.call('GET', f"/requests/{item['id']}")['item'], item)

    def test_validation(self):
        self.login()
        for title, description in [('', 'Descrição válida'), ('ab', 'Descrição válida'), ('abc', ''), ('a'*151, 'Descrição válida'), ('abc', 'a'*5001)]:
            with self.subTest(title=title[:10], length=len(description)):
                self.call('POST', '/requests', 400, title=title, description=description)

    def test_permissions(self):
        user = self.login()
        self.assertTrue(all(i['author_id'] == user['id'] for i in self.call('GET', '/requests')['items']))
        self.call('GET', '/requests/2', 403)
        self.call('PATCH', '/requests/1/decision', 403, status='Aprovado')
        self.call('GET', '/roadmap')
        self.call('GET', '/reports', 403)

    def test_approval_and_priority(self):
        self.login('ricardo')
        self.call('PATCH', '/requests/1/priority', 409, priority='Alta')
        self.assertEqual(self.call('PATCH', '/requests/1/decision', status='Aprovado')['item']['status'], 'Aprovado')
        self.call('PATCH', '/requests/1/decision', 409, status='Rejeitado')
        self.call('PATCH', '/requests/1/priority', 400, priority='Invalid')
        self.assertEqual(self.call('PATCH', '/requests/1/priority', priority='Alta')['item']['priority'], 'Alta')

    def test_rejection(self):
        self.login('ricardo')
        self.assertEqual(self.call('PATCH', '/requests/1/decision', status='Rejeitado')['item']['status'], 'Rejeitado')
        self.call('POST', '/roadmap/1', 409)

    def test_roadmap(self):
        self.login('ricardo')
        self.call('PATCH', '/requests/1/decision', status='Aprovado')
        self.call('POST', '/roadmap/1')
        self.call('POST', '/roadmap/1', 409)
        self.call('PATCH', '/roadmap/order', 400, ids=[1, 1])
        self.call('PATCH', '/roadmap/order', ids=[1, 3, 2])
        self.assertEqual([i['id'] for i in self.call('GET', '/roadmap')['items']], [1, 3, 2])
        self.call('DELETE', '/roadmap/1')
        self.assertIsNone(self.call('GET', '/requests/1')['item']['roadmap_order'])

    def test_planning_and_reports(self):
        self.login('ana')
        self.call('PATCH', '/requests/3/planning', 400, deadline='invalid')
        item = self.call('PATCH', '/requests/3/planning', deadline='2027-03-01', team='Atlas', responsible='Sofia')['item']
        self.assertEqual(item['deadline'], '2027-03-01')
        self.assertEqual(item['responsible'], 'Sofia')
        self.assertEqual(self.call('GET', '/reports')['requests'], {'Pendente': 1, 'Aprovado': 2, 'Rejeitado': 1})

    def test_development(self):
        self.login('sofia')
        self.call('PATCH', '/requests/3/development', 409, status='Concluído')
        self.call('PATCH', '/requests/3/development', status='Em desenvolvimento')
        self.call('POST', '/requests/3/updates', 400, kind='Atualização', description='')
        for kind in ['Atualização', 'Dificuldade']:
            self.call('POST', '/requests/3/updates', 201, kind=kind, description='Registo de teste')
        self.assertEqual(self.call('PATCH', '/requests/3/development', status='Concluído')['item']['dev_status'], 'Concluído')
        kinds = [h['kind'] for h in self.call('GET', '/requests/3')['history']]
        self.assertIn('Atualização', kinds)
        self.assertIn('Dificuldade', kinds)
