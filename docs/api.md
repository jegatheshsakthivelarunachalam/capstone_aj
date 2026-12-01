# API Reference

<!-- api-doc-sync-metadata:eyJtb2RlbF92ZXJzaW9uIjoxLCJvcGVuYXBpX3ZlcnNpb24iOiIzLjEuMCIsIm9wZXJhdGlvbnMiOlt7Im1ldGhvZCI6IkdFVCIsInBhcmFtZXRlcnMiOltdLCJwYXRoIjoiL2hlYWx0aCIsInJlcXVlc3RfYm9keSI6bnVsbCwicmVzcG9uc2VzIjpbeyJkZXNjcmlwdGlvbiI6Ik9LIiwiaGVhZGVycyI6W10sInNjaGVtYXMiOltdLCJzdGF0dXMiOiIyMDAifV0sInN1bW1hcnkiOiJOb3QgRm91bmQiLCJ0YWdzIjpbXX0seyJtZXRob2QiOiJHRVQiLCJwYXJhbWV0ZXJzIjpbXSwicGF0aCI6Ii9wYXRpZW50cyIsInJlcXVlc3RfYm9keSI6bnVsbCwicmVzcG9uc2VzIjpbeyJkZXNjcmlwdGlvbiI6IlBhdGllbnQgbGlzdCIsImhlYWRlcnMiOltdLCJzY2hlbWFzIjpbeyJtZWRpYV90eXBlIjoiYXBwbGljYXRpb24vanNvbiIsIm5hbWUiOiJOb3QgRm91bmQiLCJzY2hlbWEiOnsiaXRlbXMiOnsicHJvcGVydGllcyI6eyJlbWFpbCI6eyJ0eXBlIjoic3RyaW5nIn0sImZpcnN0X25hbWUiOnsidHlwZSI6InN0cmluZyJ9LCJwYXRpZW50X2lkIjp7InR5cGUiOiJpbnRlZ2VyIn0sInBob25lIjp7InR5cGUiOiJzdHJpbmcifX0sInR5cGUiOiJvYmplY3QifSwidHlwZSI6ImFycmF5In19XSwic3RhdHVzIjoiMjAwIn1dLCJzdW1tYXJ5IjoiTGlzdCBwYXRpZW50cyIsInRhZ3MiOltdfV0sInBhdGhzIjpbeyJwYXRoIjoiL2hlYWx0aCIsInN1bW1hcnkiOiJOb3QgRm91bmQifSx7InBhdGgiOiIvcGF0aWVudHMiLCJzdW1tYXJ5IjoiTm90IEZvdW5kIn1dLCJzY2hlbWFfY291bnQiOjEsInNjaGVtYXMiOlt7Im1lZGlhX3R5cGUiOiJzY2hlbWEiLCJuYW1lIjoiUGF0aWVudCIsInNjaGVtYSI6eyJwcm9wZXJ0aWVzIjp7ImVtYWlsIjp7InR5cGUiOiJzdHJpbmcifSwiZmlyc3RfbmFtZSI6eyJ0eXBlIjoic3RyaW5nIn0sInBhdGllbnRfaWQiOnsidHlwZSI6ImludGVnZXIifSwicGhvbmUiOnsidHlwZSI6InN0cmluZyJ9fSwidHlwZSI6Im9iamVjdCJ9fV0sInRhZ3MiOltdLCJtaXNzaW5nX2ZhY3RzIjpbXX0= -->

## Operations

### `GET /health`

- **Summary:** Not Found

#### Parameters

- Not Found

#### Request Body

- Not Found

#### Responses

##### Status 200

- **Description:** OK
- **Headers:** Not Found
- **Schema:** Not Found

### `GET /patients`

- **Summary:** List patients

#### Parameters

- Not Found

#### Request Body

- Not Found

#### Responses

##### Status 200

- **Description:** Patient list
- **Headers:** Not Found
- **Schema:** application/json — array

## Schemas

### Patient

```json
{
  "properties": {
    "email": {
      "type": "string"
    },
    "first_name": {
      "type": "string"
    },
    "patient_id": {
      "type": "integer"
    },
    "phone": {
      "type": "string"
    }
  },
  "type": "object"
}
```
