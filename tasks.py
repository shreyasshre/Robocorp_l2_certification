from robocorp.tasks import task
from robocorp import browser
from robocorp import excel
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive
import os
import shutil


@task
def robot_spare_bin_python_automation():
    """
    Main orchestrator for Level 2 Certification.
    Steps:
      1. Open the intranet orders website.
      2. Download and read the transaction data file.
      3. Loop through rows and process form fields dynamically.
      4. Export PDF screenshots and receipts.
    """
    clean_output_folders()
    browser.configure(headless=False)
    
    open_robot_order_website()
    download_and_parse_orders()
    zip_receipts()

def open_robot_order_website():
    browser.goto("https://robotsparebinindustries.com/#/robot-order")
    

def order_robot(head, body, legs, address):  
    page = browser.page()  
    page.click("button:text('OK')")
    page.select_option("#head", head)
    page.click(f"#id-body-{body}")
    page.fill("input[placeholder='Enter the part number for the legs']", legs)
    page.fill("#address", address)
    while True:
        page.click("#order")
        if page.locator("#receipt").is_visible():
            order_number = page.locator("xpath=//div[@id='receipt']/p").first.text_content()
            store_receipt_as_pdf_with_screenshot(order_number)
            break

    page.click("#order-another")


def download_and_parse_orders():
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", target_file="output/orders.csv",overwrite=True)
    library = Tables()
    orders = library.read_table_from_csv(
        "output/orders.csv", header=True
    )
    for row in orders:
        order_robot(row['Head'], row['Body'], row['Legs'], row['Address'])

def store_receipt_as_pdf_with_screenshot(order_number):
    """
    Captures the receipt HTML, takes a screenshot of the previewed robot,
    merges them into a single PDF, and cleans up the temporary files.
    """
    page = browser.page()
    pdf_library = PDF()
    
    pdf_path = f"output/receipts/receipt_{order_number}.pdf"
    screenshot_path = f"output/screenshots/robot_{order_number}.png"
    receipt_element_html = page.locator("#receipt").inner_html()
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    
    # 4. Create the base PDF from the HTML receipt content
    pdf_library.html_to_pdf(receipt_element_html, pdf_path)
    
    # 5. Embed the screenshot into the newly created PDF receipt
    # We append the image to the document container
    pdf_library.add_watermark_image_to_pdf(
        image_path=screenshot_path,
        source_path=pdf_path,
        output_path=pdf_path
    )
    
def zip_receipts():
    """Archives all PDF receipts into a single ZIP file inside the output directory."""
    archive = Archive()
    archive.archive_folder_with_zip(
        folder="output/receipts",
        archive_name="output/receipts_archive.zip",
        include="*.pdf"
    )


def clean_output_folders():
    """Deletes and recreates the receipts and screenshots directories to ensure a clean run."""
    folders = ["output/receipts", "output/screenshots"]
    
    for folder in folders:
        if os.path.exists(folder):
            shutil.rmtree(folder)  # Deletes folder and all its contents
        os.makedirs(folder, exist_ok=True)  # Creates a fresh, empty folder