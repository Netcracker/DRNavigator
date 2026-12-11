*** Settings ***
Documentation    Site-manager containers follow the platform container hardening rules (CH1-CH12).
Library          ../../lib/SiteManagerLibrary.py

*** Test Cases ***
Site-Manager Containers Are Hardened
    [Tags]    container-hardening
    Site Manager Containers Should Be Hardened
