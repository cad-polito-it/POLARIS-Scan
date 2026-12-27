# Copyright (c) 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
#
# Authors:
# - Gabriele Belli  - gabriele.belli [at] studenti.polito.it or gb210403 [at] gmail.com
# - Filippo Carlone  - filippo.carlone [at] polito.it or filippo.carlone [at] studenti.polito.it
# - Josie Esteban Rodriguez Condia  - josie.rodriguez [at] polito.it
# - Riccardo Cantoro  - riccardo.cantoro [at] polito.it
# - Matteo Sonza Reorda  - matteo.sonzareorda [at] polito.it
#
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#

polaris_scan_report = "polaris_scan.rpt"
version = "0.1.0"


LIBRARIES = {
    "nangate45": {
        "repo": "The-OpenROAD-Project/OpenROAD-flow-scripts",
        "commit": "ecb3cfdeb1cafd5c096dc4b3700f97a50329509c",
        "dest_dir": "Tech/Syn_libraries/nangate45",
        "files": [
            {
                "remote": "flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib",
                "local": "NangateOpenCellLibrary_typical.lib",
                "sha256": "8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1",
            },
            {
                "remote": "flow/platforms/nangate45/LICENSE",
                "local": "LICENSE",
                "sha256": None,
            },
        ],
    },
    "sg13g2": {
        "repo": "IHP-GmbH/IHP-Open-PDK",
        "commit": "266cbed6138836b16a0e19f3728d1f515007870a",
        "dest_dir": "Tech/Syn_libraries/sg13g2",
        "files": [
            {
                "remote": "ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib",
                "local": "sg13g2_stdcell_typ_1p20V_25C.lib",
                "sha256": "7677a8918689f452e80405ad16a83e744709342574f2aedcc507c2758986b396",
            },
            {
                "remote": "LICENSE",
                "local": "LICENSE",
                "sha256": None,
            },
        ],
    },
}