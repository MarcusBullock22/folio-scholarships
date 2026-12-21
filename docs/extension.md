# Browser helper

Chrome and Edge can load the [extension directory](../extension) through **Extensions → Developer mode → Load unpacked**. The helper uses the active tab and browser session storage. It has no permanent access to sponsor sites.

1. **Prepare packet** is available on a completed application at `http://127.0.0.1:5055`. The packet contains the name, email, school, degree, major, GPA and essay.
2. On the official HTTPS form, the helper compares the tab's origin with the saved application origin. Only matching origins can receive the packet.
3. The applicant maps individual values to visible, empty text fields. A site can read those values immediately. The helper is intended only for forms that permit assisted entry.
4. Filling clears the packet. **Clear saved packet** also removes it manually. Packets expire for use after ten minutes.

The helper skips passwords, hidden fields, existing answers and file inputs. Embedded forms and custom widgets may require manual entry. Submission, signatures and document uploads remain on the sponsor site.
