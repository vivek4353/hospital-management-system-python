# Hospital Management System - Bug Fixes

## Issues to Fix:

### 1. Patient Module - Delete Button Not Working
- **Issue**: Delete button uses `<a>` tag with GET request
- **Solution**: Convert to form with POST method

### 2. Doctor Module - Delete Button Not Working
- **Issue**: Delete button uses `<a>` tag with GET request
- **Solution**: Convert to form with POST method

### 3. Billing - View and Print Buttons Not Working
- **Issue**: Need to verify routes and ensure they work properly
- **Solution**: Check and fix routes if needed

### 4. Laboratory - Lab Reports Not Working
- **Issue**: LabReport model missing `patient` and `test` relationships
- **Solution**: Add relationships to LabReport model in app.py

### 5. Rooms - Add, Assign, Edit Not Working
- **Issue**: Need to verify routes are accessible
- **Solution**: Check and fix routes if needed

### 6. Discharge Module Not Working
- **Issue**: Discharge model missing `patient` relationship
- **Solution**: Add relationship to Discharge model in app.py

## Files to Modify:

1. `app.py` - Add missing relationships to LabReport and Discharge models
2. `templates/patients.html` - Change delete button to form with POST
3. `templates/doctors.html` - Change delete button to form with POST

## Plan:

- [x] 1. Fix LabReport model - Add patient and test relationships
- [x] 2. Fix Discharge model - Add patient relationship  
- [x] 3. Fix Patient delete button - Convert to POST form
- [x] 4. Fix Doctor delete button - Convert to POST form
- [x] 5. Verify and test all fixes
