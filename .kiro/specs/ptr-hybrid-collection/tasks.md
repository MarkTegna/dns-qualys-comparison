# Implementation Plan: PTR Hybrid Collection Bugfix

## Overview

This implementation adds a hybrid PTR record collection method to the DNSQueryEngine that combines zone transfers with direct PTR queries. The approach first attempts zone transfers (existing behavior), then performs direct queries for any SQL IPs not found in zone transfers. This ensures accurate DNS record collection even when PTR records exist but cannot be collected via zone transfer.

## Tasks

- [ ] 1. Implement hybrid collection method in DNSQueryEngine
  - [x] 1.1 Add `collect_ptr_records_hybrid()` method to DNSQueryEngine class
    - Accept `sql_ip_addresses: List[str]` parameter
    - Return `Dict[str, str]` mapping IP to hostname
    - Implement algorithm: zone transfers → identify unfound IPs → direct queries → merge results
    - Add comprehensive logging at each stage (start, zone transfer complete, direct queries start/progress/complete, final summary)
    - Wrap entire method in try-except to prevent unhandled exceptions
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 3.1, 3.2, 3.3, 3.4, 3.5, 5.1, 5.2, 5.3, 5.4, 5.5, 6.5, 7.1, 7.2_
  
  - [ ]* 1.2 Write property test for unfound IPs receive direct queries
    - **Property 1: Unfound IPs receive direct queries**
    - **Validates: Requirements 1.3, 3.2**
  
  - [ ]* 1.3 Write property test for successful queries included in results
    - **Property 2: Successful queries are included in results**
    - **Validates: Requirements 1.4, 4.2**
  
  - [ ]* 1.4 Write property test for failed queries handled gracefully
    - **Property 3: Failed queries are handled gracefully**
    - **Validates: Requirements 1.5, 6.2**
  
  - [ ]* 1.5 Write property test for zone transfer IPs skip direct queries
    - **Property 4: Zone transfer IPs skip direct queries**
    - **Validates: Requirements 3.1**
  
  - [ ]* 1.6 Write property test for no unhandled exceptions
    - **Property 5: No unhandled exceptions**
    - **Validates: Requirements 6.5**

- [ ] 2. Add unit tests for hybrid collection method
  - [ ]* 2.1 Write unit test for mixed results scenario
    - Test with SQL IPs where some are in zone transfers, some need direct queries
    - Verify correct IPs are queried directly and results are merged correctly
    - _Requirements: 1.3, 1.4, 3.1, 3.2_
  
  - [ ]* 2.2 Write unit test for empty SQL IP list
    - Test with empty list of SQL IPs
    - Verify returns empty dictionary without errors
    - _Requirements: 6.5_
  
  - [ ]* 2.3 Write unit test for all IPs found in zone transfers
    - Test with SQL IPs that all exist in zone transfer results
    - Verify no direct queries are performed, zone transfer results returned
    - _Requirements: 3.1_
  
  - [ ]* 2.4 Write unit test for no IPs found in zone transfers
    - Test with SQL IPs with no zone transfer results
    - Verify direct queries performed for all IPs
    - _Requirements: 1.3, 3.2_
  
  - [ ]* 2.5 Write unit test for DNS server unreachable edge case
    - Test with DNS server down
    - Verify returns empty dictionary, logs errors, no exceptions
    - _Requirements: 6.3, 6.5_
  
  - [ ]* 2.6 Write unit test for invalid IP addresses edge case
    - Test with list including invalid IP formats
    - Verify invalid IPs handled gracefully, no exceptions
    - _Requirements: 6.5_

- [x] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Integrate hybrid collection into main application
  - [x] 4.1 Update main.py to use hybrid collection method
    - Replace `dns_engine.collect_all_ptr_records()` call with `dns_engine.collect_ptr_records_hybrid(ip_addresses)`
    - Update log message to reflect hybrid approach
    - Pass `ip_addresses` list (extracted from SQL records) to hybrid method
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  
  - [ ]* 4.2 Write integration test for main application flow
    - Test full application execution with hybrid collection
    - Verify results passed correctly to comparison engine
    - _Requirements: 4.3, 4.4, 4.5_

- [ ] 5. Verify backward compatibility
  - [ ]* 5.1 Write unit test for collect_all_ptr_records still works
    - Test that existing collect_all_ptr_records method works exactly as before
    - Verify method signature unchanged, zone transfer only behavior
    - _Requirements: 8.1, 8.2, 8.4, 8.5_
  
  - [ ]* 5.2 Run all existing tests to verify no regressions
    - Execute full test suite to ensure existing functionality unchanged
    - Verify ComparisonEngine continues to work without modification
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 4.5, 8.2, 8.4, 8.5_

- [x] 6. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties using Hypothesis library (minimum 100 iterations each)
- Unit tests validate specific examples and edge cases
- The hybrid method reuses existing `collect_all_ptr_records()` and `query_ptr()` methods to minimize code changes
- Backward compatibility is maintained by keeping existing methods unchanged
