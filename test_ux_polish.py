#!/usr/bin/env python3

import os

def test_ux_polish():
    """Verify UX polish improvements are implemented"""
    
    print("=== TESTING UX POLISH IMPROVEMENTS ===")
    
    # 1. Check CSS improvements
    print("\n1. Checking CSS enhancements...")
    
    with open('frontend/css/main.css', 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    css_features = [
        '.pagination',
        '.stats-grid',
        '.stat-card',
        '.search-box',
        '.filter-group',
        '.role-badge',
        '.severity-badge',
        '.alert',
        'body.dashboard',
        '@keyframes dots'
    ]
    
    missing_css = []
    for feature in css_features:
        if feature not in css_content:
            missing_css.append(feature)
    
    if missing_css:
        print("FAIL: Missing CSS features:")
        for f in missing_css:
            print(f"  - {f}")
        return False
    
    print("PASS: CSS enhancements implemented")
    
    # 2. Check admin dashboard improvements
    print("\n2. Checking admin dashboard enhancements...")
    
    with open('frontend/admin.html', 'r', encoding='utf-8') as f:
        admin_html = f.read()
    
    admin_features = [
        'class="search-box"',
        'class="filter-group"',
        'id="logs-stats"',
        'id="logs-pagination"',
        'class="btn-secondary"',
        'class="dashboard"'
    ]
    
    missing_admin = []
    for feature in admin_features:
        if feature not in admin_html:
            missing_admin.append(feature)
    
    if missing_admin:
        print("FAIL: Missing admin features:")
        for f in missing_admin:
            print(f"  - {f}")
        return False
    
    print("PASS: Admin dashboard enhancements implemented")
    
    # 3. Check admin JavaScript improvements
    print("\n3. Checking admin JavaScript enhancements...")
    
    with open('frontend/js/admin.js', 'r', encoding='utf-8') as f:
        admin_js = f.read()
    
    admin_js_features = [
        'renderPagination',
        'renderStats',
        'clearFilters',
        'truncateText',
        'currentPage',
        'pageSize',
        'totalRecords'
    ]
    
    missing_admin_js = []
    for feature in admin_js_features:
        if feature not in admin_js:
            missing_admin_js.append(feature)
    
    if missing_admin_js:
        print("FAIL: Missing admin JS features:")
        for f in missing_admin_js:
            print(f"  - {f}")
        return False
    
    print("PASS: Admin JavaScript enhancements implemented")
    
    # 4. Check user dashboard improvements
    print("\n4. Checking user dashboard enhancements...")
    
    with open('frontend/user.html', 'r', encoding='utf-8') as f:
        user_html = f.read()
    
    with open('frontend/js/user.js', 'r', encoding='utf-8') as f:
        user_js = f.read()
    
    # Check for improved empty states
    if '<h3>Ready for Action</h3>' not in user_html:
        print("FAIL: User dashboard empty state not improved")
        return False
    
    if 'truncateText' not in user_js:
        print("FAIL: User JS truncateText function missing")
        return False
    
    print("PASS: User dashboard enhancements implemented")
    
    # 5. Check empty state improvements
    print("\n5. Checking empty state messaging...")
    
    empty_state_patterns = [
        'No Activity Logs Found',
        'No Policy Violations Found',
        'User Activity Lookup',
        'No Capabilities Available',
        'No Recent Activity'
    ]
    
    all_files_content = admin_html + user_html + admin_js + user_js
    
    missing_empty_states = []
    for pattern in empty_state_patterns:
        if pattern not in all_files_content:
            missing_empty_states.append(pattern)
    
    if missing_empty_states:
        print("FAIL: Missing empty state improvements:")
        for e in missing_empty_states:
            print(f"  - {e}")
        return False
    
    print("PASS: Empty state messaging improved")
    
    print("\n=== UX POLISH TEST COMPLETE ===")
    print("PASS: All UX improvements verified!")
    print("\nImplemented:")
    print("- Enhanced visual consistency")
    print("- Pagination for activity logs")
    print("- Advanced filtering with search")
    print("- Improved empty state messaging")
    print("- Statistics cards")
    print("- Role and severity badges")
    print("- Loading animations")
    print("- Responsive filter layout")
    print("- Text truncation for long content")
    print("- Alert notifications")
    
    return True

if __name__ == "__main__":
    success = test_ux_polish()
    exit(0 if success else 1)