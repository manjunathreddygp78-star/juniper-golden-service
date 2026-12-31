# Juniper Golden Record Service



A tenant-scoped backend service that ingests member and claims exports, maintains golden member records, and provides care-management APIs.



## 1. Project Overview



This service was developed for the Juniper Hills Physician Alliance ACO scenario.



It ingests member snapshots and recent claims, maintains member records in PostgreSQL, processes gap-closing claims, and exposes APIs for member lookup, care-manager search, prioritized worklists, and outreach outcome tracking.



The supplied dataset is synthetic.



## 2. Technology Stack



- Python 3.12

- FastAPI

- PostgreSQL 16

- SQLAlchemy

- Pydantic

- Docker

- Uvicorn

- Git and GitHub



## 3. Architecture



The service uses a layered architecture:



1\. FastAPI exposes REST endpoints.

2\. Ingestion modules process member and claim exports.

3\. SQLAlchemy manages database operations.

4\. PostgreSQL stores members, claims, outreach outcomes, and identity quarantine records.

5\. Docker packages the application for deployment.



## 4. Data Ingestion and Idempotency



Member ingestion uses a tenant-scoped source member identifier as its unique key.



- New records are inserted.

- Existing changed records are updated.

- Unchanged records are skipped.

- Duplicate source IDs within a file are rejected.

- Database transactions are rolled back on errors.



Claims use a deterministic SHA-256 fingerprint based on tenant, member, code, service date, received date, and note.



Re-ingesting an identical claim does not insert it again or close a gap again.



Only claims explicitly marked `closes_gap` close matching open care gaps. Informational claims do not close gaps.



## 5. Tenant Isolation



Every member, claim, and outreach outcome is associated with a tenant ID.



The demo tenant is configured server-side using `TENANT_ID`, defaulting to `juniper-hills-aco`.



API callers cannot choose an arbitrary tenant through request parameters.



For production, tenant identity should be derived from authenticated credentials and enforced consistently across all database operations.



## 6. API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| GET | `/healthz` | Application health |

| GET | `/readyz` | Database readiness |

| GET | `/v1/members` | Search and paginate members |

| GET | `/v1/members/{member_id}` | Retrieve a member |

| GET | `/v1/worklists/{care_manager}` | Retrieve prioritized worklist |

| POST | `/v1/members/{member_id}/outcomes` | Record outreach outcome |



Interactive API documentation is available at `/docs`.



## 7. Worklist Eligibility and Prioritization



Members are eligible for outreach only when:



- Outreach consent is `granted`.

- Enrollment status is `active`.

- At least one open care gap exists.



Members with unknown or revoked consent are excluded.



The provisional priority score is:



- Very High risk: 40 points

- High risk: 30 points

- Moderate risk: 20 points

- Low risk: 10 points

- Each open gap: additional 5 points



Never-contacted members are prioritized when scores are tied.



This is an operational assumption, not a clinically validated scoring model.



## 8. Local Setup



Create and activate a virtual environment:



```powershell

python -m venv .venv

.\.venv\Scripts\Activate.ps1

```



Install dependencies:



```powershell

pip install -r requirements.txt

```



Configure the database connection in `.env`:



```text

DATABASE_URL=postgresql+psycopg://juniper:YOUR_PASSWORD@localhost:5432/juniper_golden

```



Start the application:



```powershell

uvicorn app.main:app --reload

```



## 9. Docker



Build the image:



```powershell

docker build -t juniper-golden-service .

```



Run the container:



```powershell

docker run --rm -p 8001:8000 `

  -e DATABASE_URL="postgresql+psycopg://juniper:YOUR_PASSWORD@host.docker.internal:5432/juniper_golden" `

  juniper-golden-service

```



## 10. Assumptions and Limitations



- The supplied exports do not contain tenant IDs. Tenant context is established by server configuration.

- Absence from a snapshot is not treated as proof that a member is inactive.

- Ambiguous identity matches should be quarantined rather than automatically merged.

- Phone number alone is not sufficient to establish identity.

- The priority score is provisional and requires stakeholder validation.

- Production deployment should add authentication, authorization, stronger tenant enforcement, structured audit logging, monitoring, and automated tests.



## 11. Data Safety



The supplied dataset is synthetic. Sensitive personal information should not be written to application logs, URLs, or metrics.



## 12. Future Improvements



- Authenticated multi-tenant access.

- Automated identity matching and quarantine review.

- Automated ingestion scheduling and retry handling.

- More comprehensive automated tests.

- Production monitoring and audit trails.

- Scalable asynchronous ingestion using a message queue.




