# API overview

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | Public | Authenticate and return user summary |
| GET | `/api/auth/me` | Authenticated | Current user |
| GET | `/api/products` | Authenticated | List products |
| GET | `/api/products/<id>` | Authenticated | Product detail |
| GET | `/api/categories` | Authenticated | Categories |
| POST | `/api/cart/items` | Authenticated | Add cart item |
| PATCH | `/api/cart/items/<id>` | Owner | Update quantity |
| DELETE | `/api/cart/items/<id>` | Owner | Remove cart item |
| GET | `/api/orders` | Role permitted | List accessible orders |
| GET | `/api/orders/<id>` | Role permitted | Order detail |
| POST | `/api/simulator/preview` | Authenticated | Preview a decision without changing data |
| GET | `/api/analytics` | Authenticated | Database-derived totals |

Responses use JSON and appropriate 200, 201, 400, 401, 403, 404, 422 and 409 status codes.
