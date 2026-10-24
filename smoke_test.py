"""
Gemini API Smoke Test - Optional manual verification

Bu script sadece manuel olarak çalıştırılmalıdır.
Otomatik test suite'inin parçası DEĞİLDİR.

Usage:
    python smoke_test.py
"""
import sys

from src.ai_analyzer import AIAnalyzer, AIAnalyzerError


def main():
    """Gemini API bağlantısını test et"""
    print("=" * 60)
    print("GEMINI API SMOKE TEST")
    print("=" * 60)
    print()
    
    try:
        print("🔧 Initializing Gemini client...")
        analyzer = AIAnalyzer()
        print(f"   Model: {analyzer.model_name}")
        print()
        
        print("🌐 Testing API connection...")
        success, message = analyzer.test_connection()
        print(f"   {message}")
        print()
        
        if success:
            print("=" * 60)
            print("✅ SMOKE TEST PASSED")
            print("=" * 60)
            return 0
        else:
            print("=" * 60)
            print("❌ SMOKE TEST FAILED")
            print("=" * 60)
            return 1
            
    except AIAnalyzerError as e:
        print(f"❌ Configuration Error: {e}")
        print()
        print("Troubleshooting:")
        print("1. Check .env file exists")
        print("2. Ensure GEMINI_API_KEY is set with a real key")
        print("3. Verify GEMINI_MODEL is correct (default: gemini-2.0-flash-exp)")
        print()
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"❌ Unexpected Error: {e!s}")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
