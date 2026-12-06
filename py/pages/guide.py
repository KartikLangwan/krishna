"""How-to page (static text)."""

ACTIONS = {}


def render(q, arg):
    return """
    <section class="intro"><p class="eyebrow">GUIDE</p><h1>How to use this register</h1><p class="sub">Pehli baar use kar rahe hain? Neeche ke steps follow karein.</p></section>
    <section class="panel"><h2>Quick start</h2><ol>
      <li><b>Settings</b> me store name, address, phone aur GSTIN bharein. Yeh invoice par print hota hai.</li>
      <li><b>Settings → GitHub sync</b> me token daalein taaki data GitHub repo me save ho (optional).</li>
      <li><b>Inventory</b> me products add/edit karein. Naam ya HSN likhte hi GST rate auto-set hota hai (0%, 5%, 18%, 40%).</li>
      <li>Maal aaye to Inventory ka <b>Stock in</b> form use karein. Stock aur cost price update ho jata hai.</li>
      <li><b>New bill</b> me product choose karo, qty/rate/discount daalo, <b>Add item</b> dabao. GST, CGST/SGST aur total auto aate hain.</li>
      <li>Payment mode chuno (Cash / UPI / Card / Credit) aur <b>Save bill</b>. Invoice se print karo.</li></ol></section>
    <div class="grid2">
      <section class="panel"><h2>Payment rules</h2><ul>
        <li><b>Cash</b>: amount received daalo. Zyada diya to change dikhta hai, kam diya to balance due.</li>
        <li><b>UPI / Card</b>: poora total paid maana jata hai.</li>
        <li><b>Credit (udhaar)</b>: poora amount due. Invoice par <b>Receive payment</b> se baad me le sakte hain.</li>
        <li>Dashboard par pending udhaar dikhta hai; Bills page par <b>Due only</b> filter hai.</li></ul></section>
      <section class="panel"><h2>GST formulas</h2><ul>
        <li>Taxable = Qty × Rate − Discount</li>
        <li>GST = Taxable × GST% ÷ 100 (CGST = SGST = GST ÷ 2)</li>
        <li>Total = Taxable + GST</li>
        <li>Profit = Taxable − (Cost price × Qty)</li>
        <li>Sirf same-state sale (CGST+SGST). IGST abhi nahi.</li></ul></section></div>
    <div class="grid2">
      <section class="panel"><h2>Data &amp; backup</h2><ul>
        <li>Data pehle browser me save hota hai, phir (token ho to) GitHub ke <b>data</b> branch me.</li>
        <li>Doosre device par wahi owner/repo/token daal ke <b>Pull from GitHub</b> karein.</li>
        <li>Settings me <b>Download backup</b> se JSON file rakhein.</li>
        <li>Reports se month ka <b>CSV</b> download karein.</li></ul></section>
      <section class="panel"><h2>Common problems</h2><ul>
        <li><b>"Bill number pehle se hai"</b>: har bill ka number alag hona chahiye.</li>
        <li><b>"GSTIN galat hai"</b>: 15 character, jaise 27ABCDE1234F1Z5.</li>
        <li><b>Stock minus</b>: stock se zyada becha; Inventory me stock add karein.</li>
        <li><b>Sync error: bad token</b>: token expire ya galat hai, naya banakar Settings me daalein.</li>
        <li><b>Galat bill</b>: delete karo (stock wapas aata hai) aur dobara banao.</li></ul></section></div>"""
