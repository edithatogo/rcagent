"""Typed geometry profile for one frozen invented four-page PDF only."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from hashlib import sha256
from typing import Literal, TypedDict

Box = tuple[float, float, float, float]
PixelCrop = tuple[int, int, int, int]
Size = tuple[int, int]
Transform = tuple[float, float, float, float, float, float]

_SOURCE = "6a235ff2b3a509b92b6084f066f7a5b9a86d8db3f6cafb2fa73967cbc3623ad9"
_REFERENCE = "sha256:d8e1b14807f9732ba2dae76b2d80c5388c08cd0fe5d188061a5121a5625205c5"
_PAGES: tuple[tuple[Box, Box, int], ...] = (
    ((0, 0, 121, 101), (0, 0, 121, 101), 0),
    ((-10, -20, 170, 130), (10, 0, 151, 103), 90),
    ((-70, -40, 71, 81), (-60, -30, 69, 79), 180),
    ((13, 22, 164, 143), (20, 30, 153, 137), 270),
)
_ROTATIONS = (0, 90, 180, 270)
_SCALES = (1.0, 1.25, 2.0)
_CROP_PROFILES = ("none", "asymmetric")
_CROPS: tuple[Box, ...] = ((0, 0, 0, 0), (7.3, 11.2, 13.1, 5.7))

# Exact PNG identities from the frozen 96-attempt geometry receipt, ordered by
# page, additional rotation, scale and crop profile. No caller-defined allowlist.
_EXPECTED_PNG = (
    "e97d9d0ede34b5e9a0e9040e4cf3f8e839a63620774d9f2825ff6849a58f4a3e",
    "1a64468fca78c1d0839ee71a8c04ae2cda23be50d4f683e5ccef2e797122058e",
    "882ad0a9d3613d9e336f3e233555b803090ff0a78528284eec5bcc98c46a3606",
    "d4cce2f486222b41d1eae9dbb5de2f5ed59718d5188a0a473f8317981d872fd3",
    "283b2527b814daaa3ea17f75bccdaec752298101d9c07257fac279f0701236d5",
    "018e0db028f19ae2d26a264bffb1c6b0f431bfcd46be26077516628501a9c607",
    "53826beba138ba37d6aa19d267205cd069a4dc7273498943b3e9a38e57a71823",
    "5e501333aea21c88996e983dbab5d15b834dc808d52a856fce979028007810c0",
    "cc4ece69a64a622bfb4ea234c8d0efd42900f115c7905f7189d8a2e8c880df07",
    "a0431d19f40c123d359b59ebcff1c6d78946e25f8cd7db29508e1810616099bb",
    "63445cf0d515d28588c4f1cbfaa3344bedb9504de9b8557bf3dfbebb7fd9154f",
    "2b9ff4b4c9c248c7c77a12b48cd5bca833d8482ca0fd65706d030a023ffd9fcb",
    "098fd1a6597bb286876cf46f3c9799e1ed4ec3a0ff759bb2056637bd5e94f6fb",
    "59fa43c9ecb7383ebab9dc39681d8c840340184092dda3ae3fed2da7f3923a31",
    "06f0cd09b737756210fcd2e5ad26997257204721b166de1ab2108f6be7503382",
    "63542338dba4c965238768dbc50d760009ddd19e9fa4cd140044af90b1226a72",
    "649736eab5c82cccdc872867c52d9333c208e1876bb1425d2863990ab3bd1bca",
    "a455c62d615af1f5ad65594ef2ef8e11d7e7993e2944ccd448a6d30fb4f32ec8",
    "aa1f1a1916690b199dd37f173f1e7c207bcf2c23f159e0cc0f1694dad281a5b4",
    "078887bc262a35b08877e310077c944cb0d079371f489730b4821ae9f3bec7b7",
    "792573b3f89ed8a56f84ac1c05867c044f6d210b29f9eed82d267bf900397e80",
    "d3fce202b413bfdd6440586b67395ec422fa2c9f134758696ebb6ba845f929ce",
    "edcaa58bd22c4ce41ea8be98afa3e70551cc51332c903f6d1cca48eb13ce1b70",
    "eaa68c7cbc8c71e0f43102b5d3135fa648444672d65d6236a56b8afc508ed879",
    "71032ae06c80118e176048860a12db811a7e257edbb51838be8fe562a64f4730",
    "95fd854b855c10e8a789c2f86d21156926e4c6dc84817b5f46d616fd2c64a5de",
    "0ad287cd7635d2b2e389b4175621d5c94763540a64ecf266cf6bc725c8e410c5",
    "b76c2367346963eb4c69560711b1488c4e91a8b4cd14b155f863511977e847f6",
    "407fd5ecccc3ebef8f79931f013aff6e5848f542db73458298d887128a5db30e",
    "416b2cfdc784f0f75c1ba83939bda40ab3c47d1d2402646059e7cef0f77c22cd",
    "c4fb4129092c10b61b6f1e34980a6864b3ec89acf1d167b4d9dc8072f4f65d4a",
    "706186a9237ba42ef954965812ca06014b5a9706f55d93519d7177faea786f8b",
    "b2c1141873ad3a2acf31aead504f1e706567e78af9832628f5f56485a9626639",
    "8b25273ad8b9d89f44c5c2d9f321099432595dae02d62a24f4c60029fab3d4a6",
    "12a24afdf9beca30ea9573ad4e05b7ebeac6a7ea23258bf0b83680c08e1448b5",
    "40e4da5f6460ee922197c5e63dde82f3ddcd4ff8350cfbc1e5f332ec90493d20",
    "8671d1bfa27c8010946f723cb021a402fcc726ebb79eab9392ddb7bee162a22e",
    "21ccc9d84de31a566fae21100fafd460b72a7c0d30fabab3e3bf68c6f50cb187",
    "2f2eab970fb2894026838a0230635692cc37c608afc008d6bf8b9e06c0051307",
    "e1298f6f3d68b0e54b7fd21ab0c156d90c0d7e7d940d1d06a6ebac66bd56fd66",
    "f072f895ff7fe5b275ca55e14397f43a67121bf74f85a2fe337549e5337f1ed2",
    "9a5e055d67d561ff6e03c8154947f307c5abd2c0678b9d4f7d663e6c4fffbbaf",
    "291fc3014c498ad7bed6828d3f1fd7fcfb40b23c180d55f826dd974424e0bc57",
    "6e5f1b64d0990963696f6350f76b4eca4146491f11626ecf58c41edf4ddd32a8",
    "e1917600d4ac18a9fce6ed5230a013f6f9f3dcd4bb5df0f31ed6bbd4f5e38ea1",
    "bf66f998873d10d4ae3ceca33d456fcd955c2c6ad098f211a68c6be2ee83f660",
    "4640336ef865523d6e1d9c0928be6072aa7fb27b0b66c20e8f45b257cc3e3f4d",
    "da6d14a85de1cf67c3aa740adc173885fa18575c1688a59df058941752c3c181",
    "ae4ee75d8a34d3a9e6a36b69ee2cb33a86b38f0c44d3801f5c256ef5416386c5",
    "50244c28e32c69203171eb6320f243cfa3c64a22dd3eaacebbb792fc08599eea",
    "665f43fd19faa9ac6525197be32c235361a1115b7d0a294d5f815ccb695b2c19",
    "d469d912f7e9120179a0a4dc1d9377a50ac90730f969845e080fce8f7004b06e",
    "862d90a9fb51f1d751f50a3783e29ee914b9dfac880d2980b745f814ee7f94f5",
    "f2b4e1059a851a8675b48dbe99dc9864fad737d06726cbf7059f20b757cedf06",
    "625e95b973a48ea5a1065937a2fc6d6b3d0106e065ff2561827a04cc6b91a9e3",
    "658b2930ac9ef7333b37feaa7a95d0a31a61a4736c613a786bda7642cc1a606e",
    "ac787913224e7a9992a582f0fd6da1ba2fe83c49235b7e63de29571189f021c4",
    "22783b419dfaea36c6f72fb9227473a16d4e39d63a007888454f3a3a053c55f5",
    "586ef94e1ceb992aaf3b491ba79d6bf338b1b5b59da437a949f5c9e1e13b4f4e",
    "21b91f5f4dad18403d87e7d51cf62c656536f2c0ab1606251c81a27b3c27c3f0",
    "59e5625e28cd689304d0118f9759e08cb12cf99ce80def76714c528a5f522d13",
    "2b66b7ba2be5588ec6c27748670ad8ab530474cbf5ddf67dba69a4488d341085",
    "b4a07f311af97278942a964077796e4d467cfb6ae423a57d22e66a1ce78c4648",
    "e13ad1d1cfa674132de637f603e58acac478fb14625f863e773b6fb8dafb895f",
    "bfb30d2fd331d3eb9f087236a34ab75193fbd21c00f23fb6d45062aaa82e5ebd",
    "6f985b4f56c3346f752b3a8df6130f6b6f6dbd56ff1db3ee9b788d077d688933",
    "30b0282f367a08e06e64f80aea983a215b348ab9499940b26ba18962b4ed7aec",
    "912ff3f77a676820474a6894939ab9b9ebc46325212faa65e1e39d733ab85020",
    "db9f112baed609f066caf449c2c29eb22a4882b17bdc3944ef15815297f8e810",
    "c9f487471e669d521482336ad67ee246c8a288c655be638319695ba3861e0ca9",
    "8959563e16a1a5c523a4586ea77fb861b85f7bf129847b9e619c0fad3cd8cb38",
    "5fc09febe95a35782f9e1a39da286e5f02c20b5ca79b14e1ee3880fe312044ca",
    "825946e3447ff2d923ad758d4a418a54a511f022b2540c2c76e56378d8a971be",
    "e42ab8f5f6c6efe9b5630c5133913bfc65a27b6718f5f0c83cdd95c9744089ab",
    "6457902250d49d9ad54bb2c17a5f716d39c763f6e6a7d278ec1f6ae5bcb52cc7",
    "acd95aa23a45440eff43303d0fbe148d82c39a3e2009ecb1d387fb23811c37ad",
    "7f8f01ef11d7b6b45dbd8d3ecdc8c7f3e2d915e4206954d5defde06d3148823c",
    "ab1affb707765c5c88358f733c97eea226626c03913f0aec1e7cf5dbf1d9af01",
    "573c17f27c1f60d4fed5210f3b94b51e04e28799804fe10c3179a81ec735f799",
    "2956a63df6e5a40927af1e8a3f33b6a41a58fbd2788415391b7c84e6d290b0cd",
    "bc2b7d225fb71279945bbc52f2da84054f65e60c48032e271364e5c51f7b86e6",
    "f29294f7f0fd680e27a4e831c7eff622c3c88f397580e7769e7f202fbcf26224",
    "92361ab2bdf54db5000f95d276ba3ea31354cd652b8f089c58760f3c33132a01",
    "6137538334a9aca449798fd7e36a30425814906cb7d404a09f1654c2980557b3",
    "161c38ee0d4200473d5cc1cf2c6dd21b7145df799ef7091f04470feaf497eeab",
    "1a182a70c10a3049db9035e8f99039d286de053d5e82abda90f04bfb58748961",
    "cef33ecf1f07ccc34a5951fab698bc574deb9745d7b84970d92b39e664b705b6",
    "d6b6b57dc23bad5963014b4ac195d06eb8a993034c2899f2a2855d102af64c6a",
    "8d601669c9dd132311503f18e7dc715ac8ba901d6f8f98ffc0f0b04d931360b4",
    "3f8125b6679b796b3d61e9ee9588f2087a0e6f24a813ebb1d871b6c43210b003",
    "bf184ad5a46a790f2d938ec7943a42b3e92b8131e9f108e4316ee52caef8ab81",
    "482796094a6346a518b175361d38a43e16e203973251eef3cfe36e19350a9a80",
    "44aa22f669cb06162c06d61041127c975af806957c2f51972f6cb71fed4c84a0",
    "8ca61cfa6477c17a3d989c092ea4c04cce1e86c6b6e215b341e2e8b0635db570",
    "a908d4f057041b01ebf4525aa65a34775a78fc877de74f6cc372f7adec5be1ed",
    "2517249325379cef3573a3af80d7aab820908e7392263d7b51f9dab1326c7d98",
)


@dataclass(frozen=True)
class GeometryPlan:
    page_index: int
    media: Box
    crop_box: Box
    intrinsic_rotation: int
    additional_rotation: int
    total_rotation: int
    scale: float
    crop_profile: str
    crop: Box
    rounded_crop: PixelCrop
    size: Size
    transform: Transform
    expected_png_sha256: str


class GeometryPageEvidence(TypedDict):
    page_index: int
    page_count: Literal[4]
    media_box_pt: Box
    crop_box_pt: Box
    intrinsic_rotation: int
    additional_rotation: int
    total_rotation: int
    scale: float
    crop_profile: str
    post_rotation_crop_pt: Box
    rounded_crop_px: PixelCrop
    page_size_px: Size
    pdf_to_top_left_pixel_edges_affine: Transform
    draw_annots: Literal[False]
    may_draw_forms: Literal[False]
    compression: Literal[6]
    page_png_sha256: str
    page_png_bytes: int
    runtime_profile: Literal["linux-x64-py3135-pdfium149-pillow123-observed"]


class GeometryReceipt(TypedDict):
    schema_version: Literal["ctg-frozen-pdf-geometry-0.1-draft"]
    status: Literal["rendered_synthetic_geometry", "negative_evidence"]
    reason: str | None
    source_sha256: str
    source_bytes: int
    reference_receipt_file_sha256: str
    page: GeometryPageEvidence | None
    clinical_interpretation: Literal["disabled"]
    timeline_admission: Literal["blocked"]
    execution_authenticated: Literal[False]
    native_runtime_qualified: Literal[False]
    ctg_calibration_inferred: Literal[False]
    receipt_sha256: str


@dataclass(frozen=True)
class GeometryResult:
    receipt: GeometryReceipt
    png: bytes | None


def _digest(data: bytes) -> str:
    return "sha256:" + sha256(data).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def plan_geometry_page(
    pdf: object,
    *,
    page_index: object = 0,
    rotation: object = 0,
    scale: object = 1,
    crop_profile: object = "none",
) -> GeometryPlan:
    """Return a bounded page plan; nominal PDF canvas scale is not CTG calibration."""
    if type(pdf) is not bytes:
        raise ValueError("PDF must be bytes")
    if len(pdf) > 16_384:
        raise ValueError("geometry_pdf_size_limit")
    if sha256(pdf).hexdigest() != _SOURCE:
        raise ValueError("unadmitted_geometry_pdf")
    if type(page_index) is not int or not 0 <= page_index < len(_PAGES):
        raise ValueError("unsupported_page_index")
    if type(rotation) is not int or rotation not in _ROTATIONS:
        raise ValueError("unsupported_rotation")
    if (
        type(scale) not in (int, float)
        or not isinstance(scale, (int, float))
        or scale not in _SCALES
    ):
        raise ValueError("unsupported_scale")
    if type(crop_profile) is not str or crop_profile not in _CROP_PROFILES:
        raise ValueError("unsupported_crop")
    media, crop_box, intrinsic = _PAGES[page_index]
    total = (intrinsic + rotation) % 360
    level = float(scale)
    crop_index = _CROP_PROFILES.index(crop_profile)
    crop = _CROPS[crop_index]
    left, b, r, t = crop_box
    w, h = r - left, t - b
    rw, rh = (h, w) if total in (90, 270) else (w, h)
    full_w, full_h = math.ceil(rw * level), math.ceil(rh * level)
    sx, sy = full_w / rw, full_h / rh
    cl, cb, cr, ct = (math.ceil(v * level) for v in crop)
    size = (full_w - cl - cr, full_h - cb - ct)
    transform: Transform
    if total == 0:
        transform = (sx, 0, -sx * left - cl, 0, -sy, sy * t - ct)
    elif total == 90:
        transform = (0, sx, -sx * b - cl, sy, 0, -sy * left - ct)
    elif total == 180:
        transform = (-sx, 0, sx * r - cl, 0, sy, -sy * b - ct)
    else:
        transform = (0, -sx, sx * t - cl, -sy, 0, sy * r - ct)
    index = ((page_index * 4 + rotation // 90) * 3 + _SCALES.index(level)) * 2 + crop_index
    return GeometryPlan(
        page_index,
        media,
        crop_box,
        intrinsic,
        rotation,
        total,
        level,
        crop_profile,
        crop,
        (cl, cb, cr, ct),
        size,
        transform,
        "sha256:" + _EXPECTED_PNG[index],
    )


def _result(
    pdf: bytes, reason: str | None, page: GeometryPageEvidence | None, png: bytes | None
) -> GeometryResult:
    receipt: GeometryReceipt = {
        "schema_version": "ctg-frozen-pdf-geometry-0.1-draft",
        "status": "rendered_synthetic_geometry" if page is not None else "negative_evidence",
        "reason": reason,
        "source_sha256": _digest(pdf),
        "source_bytes": len(pdf),
        "reference_receipt_file_sha256": _REFERENCE,
        "page": page,
        "clinical_interpretation": "disabled",
        "timeline_admission": "blocked",
        "execution_authenticated": False,
        "native_runtime_qualified": False,
        "ctg_calibration_inferred": False,
        "receipt_sha256": "",
    }
    receipt["receipt_sha256"] = _digest(
        _canonical({key: value for key, value in receipt.items() if key != "receipt_sha256"})
    )
    return GeometryResult(receipt, png)


def reject_geometry_page(pdf: bytes, reason: str) -> GeometryResult:
    """Retain a source-bound negative observation without a page or waveform."""
    return _result(pdf, reason, None, None)


def bind_geometry_page(
    pdf: bytes,
    png: object,
    *,
    page_index: object = 0,
    rotation: object = 0,
    scale: object = 1,
    crop_profile: object = "none",
) -> GeometryResult:
    """Bind exact frozen output bytes; this does not authenticate native execution."""
    p = plan_geometry_page(
        pdf, page_index=page_index, rotation=rotation, scale=scale, crop_profile=crop_profile
    )
    if type(png) is not bytes or len(png) > 1_000_000 or _digest(png) != p.expected_png_sha256:
        raise ValueError("geometry_page_identity_mismatch")
    page: GeometryPageEvidence = {
        "page_index": p.page_index,
        "page_count": 4,
        "media_box_pt": p.media,
        "crop_box_pt": p.crop_box,
        "intrinsic_rotation": p.intrinsic_rotation,
        "additional_rotation": p.additional_rotation,
        "total_rotation": p.total_rotation,
        "scale": p.scale,
        "crop_profile": p.crop_profile,
        "post_rotation_crop_pt": p.crop,
        "rounded_crop_px": p.rounded_crop,
        "page_size_px": p.size,
        "pdf_to_top_left_pixel_edges_affine": p.transform,
        "draw_annots": False,
        "may_draw_forms": False,
        "compression": 6,
        "page_png_sha256": p.expected_png_sha256,
        "page_png_bytes": len(png),
        "runtime_profile": "linux-x64-py3135-pdfium149-pillow123-observed",
    }
    return _result(pdf, None, page, png)


def verify_geometry_binding(
    pdf: bytes,
    png: bytes,
    receipt: object,
    *,
    page_index: object = 0,
    rotation: object = 0,
    scale: object = 1,
    crop_profile: object = "none",
) -> None:
    """Recompute the exact geometry receipt with no native runtime call."""
    expected = bind_geometry_page(
        pdf, png, page_index=page_index, rotation=rotation, scale=scale, crop_profile=crop_profile
    ).receipt
    if _canonical(receipt) != _canonical(expected):
        raise ValueError("geometry_receipt_binding_mismatch")
