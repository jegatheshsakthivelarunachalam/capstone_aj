# API Reference

<!-- api-doc-sync-metadata:eyJtb2RlbF92ZXJzaW9uIjoxLCJvcGVuYXBpX3ZlcnNpb24iOiIzLjEuMCIsIm9wZXJhdGlvbnMiOlt7Im1ldGhvZCI6IkdFVCIsInBhcmFtZXRlcnMiOltdLCJwYXRoIjoiL2FwcG9pbnRtZW50cyIsInJlcXVlc3RfYm9keSI6bnVsbCwicmVzcG9uc2VzIjpbeyJkZXNjcmlwdGlvbiI6IkFwcG9pbnRtZW50IGxpc3QiLCJoZWFkZXJzIjpbXSwic2NoZW1hcyI6W3sibWVkaWFfdHlwZSI6ImFwcGxpY2F0aW9uL2pzb24iLCJuYW1lIjoiTm90IEZvdW5kIiwic2NoZW1hIjp7Iml0ZW1zIjp7InByb3BlcnRpZXMiOnsiYXBwb2ludG1lbnRfZGF0ZSI6eyJmb3JtYXQiOiJkYXRlIiwidHlwZSI6InN0cmluZyJ9LCJhcHBvaW50bWVudF9pZCI6eyJ0eXBlIjoiaW50ZWdlciJ9LCJwYXRpZW50X2lkIjp7InR5cGUiOiJpbnRlZ2VyIn0sInN0YXR1cyI6eyJ0eXBlIjoic3RyaW5nIn19LCJ0eXBlIjoib2JqZWN0In0sInR5cGUiOiJhcnJheSJ9fV0sInN0YXR1cyI6IjIwMCJ9XSwic3VtbWFyeSI6Ikxpc3QgYXBwb2ludG1lbnRzIiwidGFncyI6W119LHsibWV0aG9kIjoiR0VUIiwicGFyYW1ldGVycyI6W10sInBhdGgiOiIvaGVhbHRoIiwicmVxdWVzdF9ib2R5IjpudWxsLCJyZXNwb25zZXMiOlt7ImRlc2NyaXB0aW9uIjoiT0siLCJoZWFkZXJzIjpbXSwic2NoZW1hcyI6W10sInN0YXR1cyI6IjIwMCJ9XSwic3VtbWFyeSI6Ik5vdCBGb3VuZCIsInRhZ3MiOltdfSx7Im1ldGhvZCI6IkdFVCIsInBhcmFtZXRlcnMiOltdLCJwYXRoIjoiL3BhdGllbnRzIiwicmVxdWVzdF9ib2R5IjpudWxsLCJyZXNwb25zZXMiOlt7ImRlc2NyaXB0aW9uIjoiUGF0aWVudCBsaXN0IiwiaGVhZGVycyI6W10sInNjaGVtYXMiOlt7Im1lZGlhX3R5cGUiOiJhcHBsaWNhdGlvbi9qc29uIiwibmFtZSI6Ik5vdCBGb3VuZCIsInNjaGVtYSI6eyJpdGVtcyI6eyJwcm9wZXJ0aWVzIjp7ImVtYWlsIjp7InR5cGUiOiJzdHJpbmcifSwiZmlyc3RfbmFtZSI6eyJ0eXBlIjoic3RyaW5nIn0sInBhdGllbnRfaWQiOnsidHlwZSI6ImludGVnZXIifSwicGhvbmUiOnsidHlwZSI6InN0cmluZyJ9fSwidHlwZSI6Im9iamVjdCJ9LCJ0eXBlIjoiYXJyYXkifX1dLCJzdGF0dXMiOiIyMDAifV0sInN1bW1hcnkiOiJMaXN0IHBhdGllbnRzIiwidGFncyI6W119XSwicGF0aHMiOlt7InBhdGgiOiIvYXBwb2ludG1lbnRzIiwic3VtbWFyeSI6Ik5vdCBGb3VuZCJ9LHsicGF0aCI6Ii9oZWFsdGgiLCJzdW1tYXJ5IjoiTm90IEZvdW5kIn0seyJwYXRoIjoiL3BhdGllbnRzIiwic3VtbWFyeSI6Ik5vdCBGb3VuZCJ9XSwic2NoZW1hX2NvdW50IjoxLCJzY2hlbWFzIjpbeyJtZWRpYV90eXBlIjoic2NoZW1hIiwibmFtZSI6IlBhdGllbnQiLCJzY2hlbWEiOnsicHJvcGVydGllcyI6eyJlbWFpbCI6eyJ0eXBlIjoic3RyaW5nIn0sImZpcnN0X25hbWUiOnsidHlwZSI6InN0cmluZyJ9LCJwYXRpZW50X2lkIjp7InR5cGUiOiJpbnRlZ2VyIn0sInBob25lIjp7InR5cGUiOiJzdHJpbmcifX0sInR5cGUiOiJvYmplY3QifX1dLCJ0YWdzIjpbXSwibWlzc2luZ19mYWN0cyI6W119 -->

## Operations

### `GET /appointments`

- **Summary:** List appointments

#### Parameters

- Not Found

#### Request Body

- Not Found

#### Responses

##### Status 200

- **Description:** Appointment list
- **Headers:** Not Found
- **Schema:** application/json — array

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
