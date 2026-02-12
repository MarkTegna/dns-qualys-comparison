# Requirements Document: PTR Hybrid Collection Bugfix

## Introduction

This bugfix addresses a critical issue where the DNS-Qualys Comparison Application incorrectly reports IP addresses as "Missing from DNS" when they have valid PTR records that can be queried directly, but are not collected via zone transfers. The application currently relies solely on zone transfers to collect PTR records, which fails when zones are not discoverable via `dnscmd /EnumZones` or when zone transfers are denied (NOTAUTH error).

The root cause is that some PTR records exist in parent zones that either don't appear in the zone enumeration or cannot be transferred due to authorization restrictions. However, these PTR records can still be queried directly using standard PTR lookups.

This bugfix implements a hybrid collection approach that combines zone transfers (where possible) with direct PTR queries (as fallback) to ensure accurate DNS record collection.

## Glossary

- **PTR_Record**: A DNS pointer record that maps an IP address to a hostname
- **Zone_Transfer**: An AXFR operation that retrieves all records from a DNS zone
- **Direct_PTR_Query**: A standard DNS query for a single IP address's PTR record
- **Hybrid_Collection**: The combination of zone transfer and direct query methods
- **DNS_Query_Engine**: The component responsible for collecting PTR records from DNS
- **Comparison_Engine**: The component that compares SQL and DNS records
- **NOTAUTH_Error**: DNS error indicating zone transfer is not authorized
- **Missing_From_DNS**: IPs from SQL that have no corresponding PTR record in DNS

## Requirements

### Requirement 1: Hybrid PTR Collection

**User Story:** As a system administrator, I want the application to use both zone transfers and direct PTR queries, so that all valid PTR records are discovered regardless of zone transfer availability.

#### Acceptance Criteria

1. WHEN collecting PTR records, THE DNS_Query_Engine SHALL first attempt to collect records via zone transfers from all discovered zones
2. WHEN zone transfer collection is complete, THE DNS_Query_Engine SHALL identify which SQL IPs were not found in the transferred zones
3. FOR each unfound IP, THE DNS_Query_Engine SHALL perform a direct PTR query
4. WHEN a direct PTR query succeeds, THE DNS_Query_Engine SHALL add the IP-to-hostname mapping to the collected results
5. WHEN a direct PTR query fails, THE DNS_Query_Engine SHALL log the failure and mark the IP as having no PTR record

### Requirement 2: Preserve Existing Zone Transfer Behavior

**User Story:** As a system administrator, I want zone transfer collection to continue working as before, so that the application remains efficient for zones that can be transferred.

#### Acceptance Criteria

1. THE DNS_Query_Engine SHALL continue to discover reverse zones using `dnscmd /EnumZones`
2. THE DNS_Query_Engine SHALL continue to perform zone transfers for all discovered zones
3. WHEN zone transfers succeed, THE DNS_Query_Engine SHALL extract PTR records using the existing extraction logic
4. THE DNS_Query_Engine SHALL maintain the existing logging for zone transfer operations
5. THE DNS_Query_Engine SHALL continue to handle zone transfer errors (NOTAUTH, timeout, etc.) as before

### Requirement 3: Direct PTR Query Fallback

**User Story:** As a system administrator, I want direct PTR queries to be performed only for IPs not found via zone transfer, so that the application remains efficient and doesn't perform unnecessary queries.

#### Acceptance Criteria

1. WHEN an IP address is found in zone transfer results, THE DNS_Query_Engine SHALL NOT perform a direct PTR query for that IP
2. WHEN an IP address is not found in zone transfer results, THE DNS_Query_Engine SHALL perform a direct PTR query for that IP
3. WHEN performing direct PTR queries, THE DNS_Query_Engine SHALL use the existing `query_ptr` method
4. WHEN performing direct PTR queries, THE DNS_Query_Engine SHALL log progress every 10 queries
5. WHEN direct PTR queries are complete, THE DNS_Query_Engine SHALL log a summary of successful and failed queries

### Requirement 4: Integration with Main Application Flow

**User Story:** As a system administrator, I want the hybrid collection to integrate seamlessly with the existing application flow, so that no changes are required to other components.

#### Acceptance Criteria

1. THE DNS_Query_Engine SHALL provide a new method that accepts SQL IP addresses as input
2. THE new method SHALL return a complete dictionary mapping IP addresses to hostnames
3. THE Main_Application SHALL pass SQL IP addresses to the new hybrid collection method
4. THE Main_Application SHALL use the hybrid collection results for comparison
5. THE Comparison_Engine SHALL continue to work without modification

### Requirement 5: Logging and Observability

**User Story:** As a system administrator, I want detailed logging of the hybrid collection process, so that I can understand which IPs were found via zone transfer versus direct query.

#### Acceptance Criteria

1. WHEN starting hybrid collection, THE DNS_Query_Engine SHALL log the total number of SQL IPs to process
2. WHEN zone transfer collection completes, THE DNS_Query_Engine SHALL log how many IPs were found via zone transfer
3. WHEN starting direct PTR queries, THE DNS_Query_Engine SHALL log how many IPs require direct queries
4. WHEN direct PTR queries complete, THE DNS_Query_Engine SHALL log how many additional IPs were resolved
5. WHEN hybrid collection completes, THE DNS_Query_Engine SHALL log the final summary with total IPs resolved and total IPs with no PTR record

### Requirement 6: Error Handling and Resilience

**User Story:** As a system administrator, I want the application to handle errors gracefully during hybrid collection, so that failures in one part don't prevent the entire collection from completing.

#### Acceptance Criteria

1. WHEN a zone transfer fails, THE DNS_Query_Engine SHALL log the error and continue with remaining zones
2. WHEN a direct PTR query fails, THE DNS_Query_Engine SHALL log the failure and continue with remaining IPs
3. WHEN DNS server is unreachable, THE DNS_Query_Engine SHALL log the error and return partial results
4. WHEN timeout occurs during direct queries, THE DNS_Query_Engine SHALL respect the configured timeout and retry settings
5. THE DNS_Query_Engine SHALL never raise unhandled exceptions that would terminate the application

### Requirement 7: Performance Considerations

**User Story:** As a system administrator, I want the hybrid collection to complete in a reasonable time, so that the application remains practical for large IP address sets.

#### Acceptance Criteria

1. THE DNS_Query_Engine SHALL perform zone transfers before direct queries to minimize total query count
2. THE DNS_Query_Engine SHALL reuse the existing DNS resolver configuration for direct queries
3. WHEN performing direct queries, THE DNS_Query_Engine SHALL respect the configured timeout values
4. THE DNS_Query_Engine SHALL log progress indicators during long-running direct query operations
5. THE DNS_Query_Engine SHALL process direct queries sequentially to avoid overwhelming the DNS server

### Requirement 8: Backward Compatibility

**User Story:** As a system administrator, I want the existing `collect_all_ptr_records` method to continue working, so that any external code or tests that depend on it are not broken.

#### Acceptance Criteria

1. THE DNS_Query_Engine SHALL maintain the existing `collect_all_ptr_records` method signature
2. THE existing `collect_all_ptr_records` method SHALL continue to work as before (zone transfer only)
3. THE new hybrid collection method SHALL have a different name to avoid confusion
4. THE DNS_Query_Engine SHALL maintain all existing public methods
5. THE DNS_Query_Engine SHALL not modify the behavior of existing methods
