"""Read-only query projection for large libraries. The frozen JSON remains authoritative."""
from contextlib import closing
import sqlite3


def build(folder, book):
    with closing(sqlite3.connect(folder/'index.sqlite')) as db, db:
        db.executescript("""
          PRAGMA foreign_keys=ON;
          CREATE TABLE metadata(app_key TEXT, version TEXT, role TEXT, revision TEXT, digest TEXT);
          CREATE TABLE pages(id TEXT PRIMARY KEY, name TEXT, module TEXT, regions TEXT);
          CREATE INDEX page_name ON pages(name);
          CREATE TABLE parents(page TEXT REFERENCES pages(id), parent TEXT REFERENCES pages(id),
                               PRIMARY KEY(page,parent));
          CREATE TABLE states(id TEXT PRIMARY KEY, page TEXT REFERENCES pages(id), name TEXT);
          CREATE INDEX state_page ON states(page);
          CREATE TABLE evidence(id TEXT PRIMARY KEY, state TEXT REFERENCES states(id),
                                time TEXT, file TEXT, sha256 TEXT);
          CREATE INDEX evidence_state ON evidence(state);
          CREATE TABLE edges(id TEXT PRIMARY KEY, src TEXT REFERENCES states(id),
                             dst TEXT REFERENCES states(id), action TEXT, cost INTEGER,
                             before_id TEXT REFERENCES evidence(id), after_id TEXT REFERENCES evidence(id));
          CREATE INDEX incoming ON edges(dst);
          CREATE INDEX outgoing ON edges(src);
          CREATE TABLE features(id TEXT PRIMARY KEY, name TEXT, domain TEXT, status TEXT, goal TEXT);
          CREATE INDEX feature_name ON features(name);
          CREATE TABLE page_features(page TEXT REFERENCES pages(id), feature TEXT REFERENCES features(id),
                                     PRIMARY KEY(page,feature));
          CREATE INDEX feature_page ON page_features(feature);
          CREATE TABLE cases(id TEXT PRIMARY KEY, feature TEXT REFERENCES features(id),
                             target TEXT, actual TEXT, proof TEXT, state TEXT REFERENCES states(id),
                             verified INTEGER, observation TEXT);
          CREATE INDEX case_feature ON cases(feature);
          CREATE TABLE gaps(queue TEXT, category TEXT, id TEXT, reason TEXT, next TEXT);
        """)
        db.execute('INSERT INTO metadata VALUES (?,?,?,?,?)', tuple(book[k] for k in
                   ('app_key', 'version', 'role', 'run_id', 'digest')))
        db.executemany('INSERT INTO pages VALUES (?,?,?,?)',
                       ((k, r['name'], book['modules'][r['module']], ' / '.join(r['regions']))
                        for k, r in book['pages'].items()))
        db.executemany('INSERT INTO parents VALUES (?,?)',
                       ((k, p) for k, r in book['pages'].items() for p in r['parents']))
        db.executemany('INSERT INTO states VALUES (?,?,?)',
                       ((k, r['page'], r['name']) for k, r in book['states'].items()))
        db.executemany('INSERT INTO evidence VALUES (?,?,?,?,?)',
                       ((k, r['state'], r['time'], r['file'], r['sha256']) for k, r in book['media'].items()))
        db.executemany('INSERT INTO edges VALUES (?,?,?,?,?,?,?)',
                       ((k, r['src'], r['dst'], r['action'], None if r['cut'] else r['cost'],
                         r['before'], r['after']) for k, r in book['edges'].items()))
        db.executemany('INSERT INTO features VALUES (?,?,?,?,?)',
                       ((k, r['name'], r['domain'], r['status'], r['goal']) for k, r in book['features'].items()))
        db.executemany('INSERT INTO page_features VALUES (?,?)',
                       ((k, f) for k, r in book['pages'].items() for f in r['features']))
        db.executemany('INSERT INTO cases VALUES (?,?,?,?,?,?,?,?)',
                       ((c['id'], k, c['target'], c['depth'], c['proof'], c.get('state') or None,
                         c['verified'], c['observation']) for k, r in book['features'].items()
                        for c in r['cases']))
        db.executemany('INSERT INTO gaps VALUES (?,?,?,?,?)',
                       ((queue, r['axis'], r['id'], r['reason'], r['next']) for queue in ('queue', 'blocked')
                        for r in book['audit'][queue]))
