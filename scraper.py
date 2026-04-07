from bs4 import BeautifulSoup


class Scraper:
    def __init__(self, html_content):
        self.soup = BeautifulSoup(html_content, "lxml")

    def get_registration_status(self):
        label = self.soup.find(
            "p", string=lambda x: x and "Registration Status" in x)

        if not label:
            return None

        container = label.find_next("div")
        spans = container.find_all("span") if container else []

        values = [span.get_text(strip=True) for span in spans]

        return " ".join(values) if values else None

    def get_trade_and_legal_name(self, tag):
        label = self.soup.find("p", string=lambda x: x and tag in x)
        name = None
        if label:
            value_tag = label.find_next("h2")
            if value_tag:
                name = value_tag.text.strip()
        return name

    def get_paired_p_value(self, label_text):
        label = self.soup.find("p", string=lambda x: x and label_text in x)

        if not label:
            return None

        value_tag = label.find_next("p")

        if value_tag:
            return value_tag.get_text(strip=True)

        return None

    def get_hsn_sac(self):
        label = self.soup.find(
            "div", string=lambda x: x and "HSN / SAC" in x
        )

        if not label:
            return []

        ul = label.find_next("ul")

        if not ul:
            return []

        return [li.get_text(strip=True) for li in ul.find_all("li")]

    def get_business_owners(self):
        label = self.soup.find(
            "div", string=lambda x: x and "Business Owners" in x
        )

        if not label:
            return []

        container = label.find_next("div")

        if not container:
            return []

        return [
            h2.get_text(strip=True)
            for h2 in container.find_all("h2")
        ]

    def get_other_gstin(self):
        label = self.soup.find(
            "div", string=lambda x: x and "Other GSTIN of the PAN" in x
        )

        if not label:
            return []

        container = label.find_next("div")

        if not container:
            return []

        result = []

        links = container.find_all("a")

        for link in links:
            gstin = link.contents[0].strip() if link.contents else ""

            span = link.find("span")
            state = span.get_text(strip=True) if span else ""

            combined = f"{gstin} {state}".strip()
            if combined:
                result.append(combined)

        return result

    def get_return_periodicity(self):
        label = self.soup.find(
            "div", string=lambda x: x and "Return Periodicity" in x
        )

        if not label:
            return []

        container = label.find_next("div")

        if not container:
            return []

        grid = container.find("div")

        if not grid:
            return []

        result = []

        items = grid.find_all("div", recursive=False)

        for item in items:
            span = item.find("span")
            if span:
                period = span.get_text(strip=True)

                suffix = item.get_text(strip=True).replace(period, "").strip()

                result.append(f"{period}{suffix}".strip())

        return result

    def get_returns(self):
        # find ALL candidate divs and match using text
        labels = self.soup.find_all("div")

        section = None

        for div in labels:
            if div.get_text(strip=True).startswith("Recent GST Returns"):
                section = div.find_parent("section")
                break

        if not section:
            return []

        result = []

        tables = section.find_all("table")

        for table in tables:
            caption = table.find("caption")
            return_type = caption.get_text(strip=True) if caption else None

            rows = table.find_all("tr")

            for row in rows:
                cols = row.find_all("td")

                if len(cols) == 3:
                    result.append({
                        "fy": cols[0].get_text(strip=True),
                        "period": cols[1].get_text(strip=True),
                        "filling_date": cols[2].get_text(strip=True),
                        "return_type": return_type
                    })

        return result
